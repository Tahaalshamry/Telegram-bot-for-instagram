"""UI templates: keyboards and formatted messages (Arabic, professional style)."""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_keyboard() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("📥  تحميل ستوري", callback_data="dl:story"),
            InlineKeyboardButton("⭐  تحميل هايلايت", callback_data="dl:highlight"),
        ],
        [
            InlineKeyboardButton("🖼  تحميل بوست", callback_data="dl:post"),
            InlineKeyboardButton("🎬  تحميل ريلز", callback_data="dl:reel"),
        ],
        [
            InlineKeyboardButton("👤  معلومات حساب", callback_data="dl:profile"),
        ],
        [
            InlineKeyboardButton("ℹ️  حول البوت", callback_data="nav:about"),
            InlineKeyboardButton("📚  المساعدة", callback_data="nav:help"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("🏠  القائمة الرئيسية", callback_data="nav:home")]]
    )


def cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("❌  إلغاء", callback_data="nav:home")],
        ]
    )


WELCOME = (
    "<b>━━━━━━━━━━━━━━━━━━━━</b>\n"
    "<b>✨  أهلاً بك يا {name}  ✨</b>\n"
    "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
    "🎯  أنا بوت <b>تحميل محتوى انستقرام</b> بسرعة وجودة عالية.\n\n"
    "📦  <b>ما يمكنني تحميله:</b>\n"
    "  ┣ 📥  الستوريات\n"
    "  ┣ ⭐  الهايلايت\n"
    "  ┣ 🖼  المنشورات (صور / فيديو)\n"
    "  ┗ 🎬  الريلز\n\n"
    "👇  اختر ما تريد تحميله من القائمة:"
)


ABOUT = (
    "<b>ℹ️  حول البوت</b>\n"
    "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
    "🤖  بوت متخصص في تحميل محتوى <b>انستقرام</b>.\n\n"
    "⚙️  <b>المميزات:</b>\n"
    "  • واجهة عربية احترافية بأزرار تفاعلية\n"
    "  • تحميل سريع وبجودة أصلية\n"
    "  • دعم الستوري، الهايلايت، البوست، الريلز\n"
    "  • إرسال الميديا مباشرة في المحادثة\n\n"
    "🔒  <i>البوت لا يحفظ بياناتك ولا يشاركها.</i>"
)


HELP = (
    "<b>📚  دليل الاستخدام</b>\n"
    "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
    "1️⃣  اضغط الزر المناسب من القائمة الرئيسية.\n"
    "2️⃣  أرسل المطلوب حسب الخيار:\n\n"
    "  🔹 <b>ستوري / هايلايت / معلومات حساب</b>\n"
    "      ↳ أرسل <b>اسم المستخدم</b> فقط (مثال: <code>instagram</code>)\n"
    "      ↳ أو رابط البروفايل\n\n"
    "  🔹 <b>بوست / ريلز</b>\n"
    "      ↳ أرسل <b>رابط</b> المنشور أو الريلز\n"
    "      ↳ مثال: <code>https://www.instagram.com/p/XXXX/</code>\n\n"
    "💡  <b>نصيحة:</b> يمكنك أيضاً إرسال أي رابط انستقرام مباشرة دون اختيار من القائمة، وسأتعرف على نوعه تلقائياً."
)


PROMPTS = {
    "story": (
        "<b>📥  تحميل ستوري</b>\n"
        "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "📨  أرسل الآن <b>اسم المستخدم</b> الذي تريد تحميل ستورياته.\n\n"
        "<b>مثال:</b>\n"
        "<code>instagram</code>\n"
        "<code>https://www.instagram.com/instagram/</code>"
    ),
    "highlight": (
        "<b>⭐  تحميل هايلايت</b>\n"
        "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "📨  أرسل <b>اسم المستخدم</b> لتحميل جميع الهايلايتات الخاصة به.\n\n"
        "<b>مثال:</b>\n"
        "<code>instagram</code>"
    ),
    "post": (
        "<b>🖼  تحميل بوست</b>\n"
        "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "📨  أرسل <b>رابط البوست</b> الآن.\n\n"
        "<b>مثال:</b>\n"
        "<code>https://www.instagram.com/p/CXXXXXXXXX/</code>"
    ),
    "reel": (
        "<b>🎬  تحميل ريلز</b>\n"
        "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "📨  أرسل <b>رابط الريلز</b> الآن.\n\n"
        "<b>مثال:</b>\n"
        "<code>https://www.instagram.com/reel/CXXXXXXXXX/</code>"
    ),
    "profile": (
        "<b>👤  معلومات حساب</b>\n"
        "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        "📨  أرسل <b>اسم المستخدم</b> لعرض معلومات الحساب وصورته."
    ),
}


def status_message(stage: str, detail: str = "") -> str:
    icons = {
        "queued": "⏳",
        "fetching": "🔍",
        "downloading": "📥",
        "uploading": "📤",
        "done": "✅",
        "error": "⚠️",
    }
    icon = icons.get(stage, "•")
    titles = {
        "queued": "في الانتظار…",
        "fetching": "جاري جلب المحتوى…",
        "downloading": "جاري التحميل…",
        "uploading": "جاري الإرسال…",
        "done": "اكتمل بنجاح",
        "error": "حدث خطأ",
    }
    title = titles.get(stage, stage)
    msg = f"<b>{icon}  {title}</b>"
    if detail:
        msg += f"\n<i>{detail}</i>"
    return msg


def error_message(reason: str) -> str:
    return (
        "<b>⚠️  تعذر إكمال العملية</b>\n"
        "<b>━━━━━━━━━━━━━━━━━━━━</b>\n\n"
        f"<b>السبب:</b> {reason}\n\n"
        "🔁  حاول مرة أخرى أو ارجع للقائمة الرئيسية."
    )
