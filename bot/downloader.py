"""Instagram downloader using yt-dlp (posts/reels) and instaloader (stories/highlights/profile)."""
from __future__ import annotations

import asyncio
import logging
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

import instaloader
import yt_dlp

logger = logging.getLogger(__name__)

INSTAGRAM_USERNAME = os.environ.get("INSTAGRAM_USERNAME", "").strip()
INSTAGRAM_PASSWORD = os.environ.get("INSTAGRAM_PASSWORD", "").strip()
SESSION_DIR = Path(__file__).parent / ".sessions"
SESSION_DIR.mkdir(exist_ok=True)


@dataclass
class MediaItem:
    path: Path
    kind: str  # "photo" or "video"
    caption: Optional[str] = None


@dataclass
class ProfileInfo:
    username: str
    full_name: str
    biography: str
    followers: int
    following: int
    posts: int
    is_private: bool
    is_verified: bool
    profile_pic_path: Optional[Path]


def _extract_username(text: str) -> str:
    text = text.strip().lstrip("@")
    m = re.search(r"instagram\.com/([A-Za-z0-9._]+)", text)
    if m:
        return m.group(1)
    return text.split("/")[0].split("?")[0]


def _make_workdir() -> Path:
    return Path(tempfile.mkdtemp(prefix="ig_", dir=Path(__file__).parent / "downloads"))


def cleanup(workdir: Path) -> None:
    try:
        shutil.rmtree(workdir, ignore_errors=True)
    except Exception:
        pass


# ─────────────────────────────  yt-dlp (posts / reels)  ─────────────────────────────


def _ytdlp_download(url: str, workdir: Path) -> List[MediaItem]:
    """Download an Instagram post/reel/IGTV via yt-dlp."""
    outtmpl = str(workdir / "%(id)s_%(playlist_index)s.%(ext)s")
    opts = {
        "outtmpl": outtmpl,
        "quiet": True,
        "no_warnings": True,
        "noplaylist": False,
        "writethumbnail": False,
        "writeinfojson": False,
        "format": "best",
        "concurrent_fragment_downloads": 4,
        "retries": 3,
    }

    info: dict = {}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)

    caption = (info or {}).get("description") or (info or {}).get("title") or None

    items: List[MediaItem] = []
    for f in sorted(workdir.iterdir()):
        if not f.is_file():
            continue
        ext = f.suffix.lower()
        if ext in {".mp4", ".mov", ".webm", ".mkv"}:
            kind = "video"
        elif ext in {".jpg", ".jpeg", ".png", ".webp"}:
            kind = "photo"
        else:
            continue
        items.append(MediaItem(path=f, kind=kind, caption=caption))
    return items


async def download_post(url: str) -> tuple[List[MediaItem], Path]:
    workdir = _make_workdir()
    items = await asyncio.to_thread(_ytdlp_download, url, workdir)
    return items, workdir


async def download_reel(url: str) -> tuple[List[MediaItem], Path]:
    return await download_post(url)


# ─────────────────────────  instaloader (stories / highlights / profile)  ─────────────────────────


def _build_loader(workdir: Path) -> instaloader.Instaloader:
    L = instaloader.Instaloader(
        dirname_pattern=str(workdir),
        filename_pattern="{date_utc}_UTC_{shortcode}",
        save_metadata=False,
        download_comments=False,
        download_geotags=False,
        download_video_thumbnails=False,
        post_metadata_txt_pattern="",
        storyitem_metadata_txt_pattern="",
        quiet=True,
        request_timeout=30,
    )
    if INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD:
        session_file = SESSION_DIR / f"session-{INSTAGRAM_USERNAME}"
        try:
            if session_file.exists():
                L.load_session_from_file(INSTAGRAM_USERNAME, str(session_file))
            else:
                L.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
                L.save_session_to_file(str(session_file))
        except Exception as e:
            logger.warning("Instagram login failed: %s", e)
    return L


def _collect_media(workdir: Path) -> List[MediaItem]:
    items: List[MediaItem] = []
    for f in sorted(workdir.rglob("*")):
        if not f.is_file():
            continue
        ext = f.suffix.lower()
        if ext in {".mp4", ".mov", ".webm", ".mkv"}:
            items.append(MediaItem(path=f, kind="video"))
        elif ext in {".jpg", ".jpeg", ".png", ".webp"}:
            items.append(MediaItem(path=f, kind="photo"))
    return items


def _download_stories_sync(username_or_url: str, workdir: Path) -> List[MediaItem]:
    if not (INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD):
        raise RuntimeError(
            "تحميل الستوري يتطلب تسجيل دخول. أضف INSTAGRAM_USERNAME و INSTAGRAM_PASSWORD في الأسرار."
        )
    username = _extract_username(username_or_url)
    L = _build_loader(workdir)
    profile = instaloader.Profile.from_username(L.context, username)
    user_id = profile.userid
    count = 0
    for story in L.get_stories(userids=[user_id]):
        for item in story.get_items():
            L.download_storyitem(item, target=username)
            count += 1
    if count == 0:
        raise RuntimeError("لا يوجد ستوري نشط لهذا الحساب حالياً، أو أن الحساب خاص ولا تتابعه.")
    return _collect_media(workdir)


def _download_highlights_sync(username_or_url: str, workdir: Path) -> List[MediaItem]:
    if not (INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD):
        raise RuntimeError(
            "تحميل الهايلايت يتطلب تسجيل دخول. أضف INSTAGRAM_USERNAME و INSTAGRAM_PASSWORD في الأسرار."
        )
    username = _extract_username(username_or_url)
    L = _build_loader(workdir)
    profile = instaloader.Profile.from_username(L.context, username)
    count = 0
    for highlight in L.get_highlights(user=profile):
        for item in highlight.get_items():
            L.download_storyitem(item, target=f"{username}_highlights/{highlight.title}")
            count += 1
    if count == 0:
        raise RuntimeError("لا توجد هايلايتات لهذا الحساب أو لا يمكن الوصول إليها.")
    return _collect_media(workdir)


def _profile_info_sync(username_or_url: str, workdir: Path) -> ProfileInfo:
    username = _extract_username(username_or_url)
    L = _build_loader(workdir)
    profile = instaloader.Profile.from_username(L.context, username)

    # Download profile picture
    pic_path: Optional[Path] = None
    try:
        L.download_profilepic(profile)
        for f in workdir.rglob("*"):
            if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                pic_path = f
                break
    except Exception:
        pic_path = None

    return ProfileInfo(
        username=profile.username,
        full_name=profile.full_name or "",
        biography=profile.biography or "",
        followers=profile.followers,
        following=profile.followees,
        posts=profile.mediacount,
        is_private=profile.is_private,
        is_verified=profile.is_verified,
        profile_pic_path=pic_path,
    )


async def download_stories(username_or_url: str) -> tuple[List[MediaItem], Path]:
    workdir = _make_workdir()
    items = await asyncio.to_thread(_download_stories_sync, username_or_url, workdir)
    return items, workdir


async def download_highlights(username_or_url: str) -> tuple[List[MediaItem], Path]:
    workdir = _make_workdir()
    items = await asyncio.to_thread(_download_highlights_sync, username_or_url, workdir)
    return items, workdir


async def get_profile_info(username_or_url: str) -> tuple[ProfileInfo, Path]:
    workdir = _make_workdir()
    info = await asyncio.to_thread(_profile_info_sync, username_or_url, workdir)
    return info, workdir


# ──────────────────────────────  URL classification  ──────────────────────────────


def classify_url(text: str) -> Optional[str]:
    """Return 'post', 'reel', 'profile' or None."""
    t = text.strip()
    if "instagram.com" not in t.lower():
        return None
    if re.search(r"/reel/|/reels/", t, re.IGNORECASE):
        return "reel"
    if re.search(r"/p/|/tv/", t, re.IGNORECASE):
        return "post"
    if re.search(r"/stories/", t, re.IGNORECASE):
        return "story"
    if re.match(r"https?://(www\.)?instagram\.com/[A-Za-z0-9._]+/?(\?.*)?$", t):
        return "profile"
    return None
