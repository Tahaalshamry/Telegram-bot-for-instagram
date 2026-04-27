"""Instagram downloader Telegram bot — entrypoint."""
from __future__ import annotations

import asyncio
import html
import logging
import os
from pathlib import Path
from typing import List

from telegram import (
    InputMediaPhoto,
    InputMediaVideo,
    Update,
)
from telegram.constants import ChatAction, ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from downloader import (
    MediaItem,
    ProfileInfo,
    classify_url,
    cleanup,
    download_highlights,
    download_post,
    download_reel,
    download_stories,
    get_profile_info,
)
import ui

logging.basicConfig(
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger("bot")

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("TELEGRAM_BOT_TOKEN is not set")

# Telegram limits
MAX_PHOTO_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_VIDEO_SIZE = 50 * 1024 * 1024  # 50 MB (bot upload limit)
MEDIA_GROUP_LIMIT = 10


# ─────────────────────────────  Handlers  ─────────────────────────────


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    name = html.escape(user.first_name or "صديقي") if user else "صديقي"
    text = ui.WELCOME.format(name=name)
    await update.effective_message.reply_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_markup=ui.main_menu_keyboard(),
        disable_web_page_preview=True,
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        ui.HELP,
        parse_mode=ParseMode.HTML,
        reply_markup=ui.back_keyboard(),
        disable_web_page_preview=True,
    )


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data or ""

    if data == "nav:home":
        context.user_data.pop("awaiting", None)
        user = update.effective_user
        name = html.escape(user.first_name or "صديقي") if user else "صديقي"
        await query.edit_message_text(
            ui.WELCOME.format(name=name),
            parse_mode=ParseMode.HTML,
            reply_markup=ui.main_menu_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if data == "nav:about":
        await query.edit_message_text(
            ui.ABOUT,
            parse_mode=ParseMode.HTML,
            reply_markup=ui.back_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if data == "nav:help":
        await query.edit_message_text(
            ui.HELP,
            parse_mode=ParseMode.HTML,
            reply_markup=ui.back_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if data.startswith("dl:"):
        kind = data.split(":", 1)[1]
        context.user_data["awaiting"] = kind
        await query.edit_message_text(
            ui.PROMPTS.get(kind, "أرسل المطلوب الآن."),
            parse_mode=ParseMode.HTML,
            reply_markup=ui.cancel_keyboard(),
            disable_web_page_preview=True,
        )
        return


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    text = (msg.text or "").strip()
    if not text:
        return

    awaiting = context.user_data.get("awaiting")

    # If user pasted an Instagram link, classify automatically
    auto = classify_url(text)
    if auto and not awaiting:
        awaiting = auto

    if not awaiting:
        await msg.reply_text(
            "أرسل /start لعرض القائمة، أو الصق رابط انستقرام مباشرة وسأتعرف على نوعه تلقائياً.",
            reply_markup=ui.main_menu_keyboard(),
        )
        return

    context.user_data.pop("awaiting", None)

    status = await msg.reply_text(
        ui.status_message("fetching"),
        parse_mode=ParseMode.HTML,
    )
    await context.bot.send_chat_action(chat_id=msg.chat_id, action=ChatAction.UPLOAD_VIDEO)

    workdir: Path | None = None
    try:
        if awaiting == "post":
            await status.edit_text(ui.status_message("downloading", "جاري تحميل البوست…"), parse_mode=ParseMode.HTML)
            items, workdir = await download_post(text)
            await _send_media(context, msg.chat_id, items, header="🖼  <b>تم تحميل البوست</b>")
        elif awaiting == "reel":
            await status.edit_text(ui.status_message("downloading", "جاري تحميل الريلز…"), parse_mode=ParseMode.HTML)
            items, workdir = await download_reel(text)
            await _send_media(context, msg.chat_id, items, header="🎬  <b>تم تحميل الريلز</b>")
        elif awaiting == "story":
            await status.edit_text(ui.status_message("downloading", "جاري جلب الستوريات…"), parse_mode=ParseMode.HTML)
            items, workdir = await download_stories(text)
            await _send_media(context, msg.chat_id, items, header=f"📥  <b>تم تحميل {len(items)} ستوري</b>")
        elif awaiting == "highlight":
            await status.edit_text(ui.status_message("downloading", "جاري جلب الهايلايتات…"), parse_mode=ParseMode.HTML)
            items, workdir = await download_highlights(text)
            await _send_media(context, msg.chat_id, items, header=f"⭐  <b>تم تحميل {len(items)} عنصر هايلايت</b>")
        elif awaiting == "profile":
            await status.edit_text(ui.status_message("fetching", "جاري جلب معلومات الحساب…"), parse_mode=ParseMode.HTML)
            info, workdir = await get_profile_info(text)
            await _send_profile(context, msg.chat_id, info)
        else:
            await msg.reply_text("اختيار غير معروف.", reply_markup=ui.main_menu_keyboard())
            return

        await status.edit_text(ui.status_message("done"), parse_mode=ParseMode.HTML)
        await msg.reply_text(
            "👇  يمكنك تحميل المزيد من القائمة:",
            reply_markup=ui.main_menu_keyboard(),
        )
    except Exception as e:
        logger.exception("Download failed")
        reason = str(e) or "خطأ غير متوقع"
        try:
            await status.edit_text(
                ui.error_message(html.escape(reason)),
                parse_mode=ParseMode.HTML,
                reply_markup=ui.main_menu_keyboard(),
            )
        except Exception:
            await msg.reply_text(
                ui.error_message(html.escape(reason)),
                parse_mode=ParseMode.HTML,
                reply_markup=ui.main_menu_keyboard(),
            )
    finally:
        if workdir is not None:
            cleanup(workdir)


# ─────────────────────────────  Media sending  ─────────────────────────────


async def _send_media(
    context: ContextTypes.DEFAULT_TYPE,
    chat_id: int,
    items: List[MediaItem],
    header: str | None = None,
) -> None:
    if not items:
        raise RuntimeError("لم يتم العثور على أي ميديا قابلة للتحميل.")

    if header:
        await context.bot.send_message(chat_id=chat_id, text=header, parse_mode=ParseMode.HTML)

    # Filter oversized files
    sendable: List[MediaItem] = []
    skipped = 0
    for it in items:
        size = it.path.stat().st_size
        limit = MAX_PHOTO_SIZE if it.kind == "photo" else MAX_VIDEO_SIZE
        if size > limit:
            skipped += 1
            continue
        sendable.append(it)

    # Group into media groups (max 10)
    for i in range(0, len(sendable), MEDIA_GROUP_LIMIT):
        chunk = sendable[i : i + MEDIA_GROUP_LIMIT]
        if len(chunk) == 1:
            it = chunk[0]
            with it.path.open("rb") as fp:
                if it.kind == "photo":
                    await context.bot.send_photo(chat_id=chat_id, photo=fp)
                else:
                    await context.bot.send_video(chat_id=chat_id, video=fp, supports_streaming=True)
        else:
            media: list = []
            files = []
            try:
                for it in chunk:
                    fp = it.path.open("rb")
                    files.append(fp)
                    if it.kind == "photo":
                        media.append(InputMediaPhoto(media=fp))
                    else:
                        media.append(InputMediaVideo(media=fp, supports_streaming=True))
                await context.bot.send_media_group(chat_id=chat_id, media=media)
            finally:
                for fp in files:
                    try:
                        fp.close()
                    except Exception:
                        pass

    if skipped:
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"⚠️  تم تجاوز <b>{skipped}</b> ملف لأنه أكبر من الحد المسموح به في تلكرام.",
            parse_mode=ParseMode.HTML,
        )


async def _send_profile(context: ContextTypes.DEFAULT_TYPE, chat_id: int, info: ProfileInfo) -> None:
    verified = "  ✅" if info.is_verified else ""
    privacy = "🔒 خاص" if info.is_private else "🌐 عام"
    name = html.escape(info.full_name) if info.full_name else "—"
    bio = html.escape(info.biography) if info.biography else "—"
    caption = (
        f"<b>👤  @{html.escape(info.username)}{verified}</b>\n"
        "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        f"<b>الاسم:</b> {name}\n"
        f"<b>الحالة:</b> {privacy}\n\n"
        f"📊  <b>إحصائيات:</b>\n"
        f"  • المتابعون: <b>{info.followers:,}</b>\n"
        f"  • يتابع: <b>{info.following:,}</b>\n"
        f"  • المنشورات: <b>{info.posts:,}</b>\n\n"
        f"📝  <b>السيرة:</b>\n<i>{bio}</i>"
    )
    if info.profile_pic_path and info.profile_pic_path.exists():
        with info.profile_pic_path.open("rb") as fp:
            await context.bot.send_photo(
                chat_id=chat_id,
                photo=fp,
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
    else:
        await context.bot.send_message(
            chat_id=chat_id,
            text=caption,
            parse_mode=ParseMode.HTML,
        )


# ─────────────────────────────  Error handler  ─────────────────────────────


async def on_error(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled error", exc_info=context.error)


# ─────────────────────────────  Main  ─────────────────────────────


def main() -> None:
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("menu", cmd_start))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_error_handler(on_error)

    logger.info("Bot is starting…")
    app.run_polling(
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
