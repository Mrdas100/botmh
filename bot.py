import os
import random
import string
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)

# ─── إعدادات ───────────────────────────────────────────
BOT_TOKEN   = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
PANEL_URL   = os.getenv("PANEL_URL", "https://cms.streamcreed.com/d33e53c4d1dc")
PANEL_USER  = os.getenv("PANEL_USER", "Bot711")
PANEL_PASS  = os.getenv("PANEL_PASS", "Mmrdas100")
PANEL_SQL   = os.getenv("PANEL_SQL",  "mmh123321")
ALLOWED_IDS = list(map(int, os.getenv("ALLOWED_IDS", "").split(","))) if os.getenv("ALLOWED_IDS") else []
# ────────────────────────────────────────────────────────

CHOOSE_PACKAGE, CHOOSE_DURATION, CHOOSE_COUNT = range(3)

# ─── StreamCreed API ────────────────────────────────────
def sc_request(params: dict) -> dict:
    params.update({
        "username": PANEL_USER,
        "password": PANEL_PASS,
        "sql_key":  PANEL_SQL,
    })
    try:
        r = requests.get(f"{PANEL_URL}/api.php", params=params, timeout=15)
        return r.json()
    except Exception as e:
        return {"error": str(e)}

def get_packages() -> list:
    res = sc_request({"action": "get_packages"})
    if isinstance(res, list):
        return res
    return []

def create_user(username: str, password: str, package_id: str, duration: int) -> dict:
    return sc_request({
        "action":     "add_member",
        "username":   username,
        "password":   password,
        "package_id": package_id,
        "duration":   duration,
        "status":     "Active",
    })

def gen_credentials() -> tuple:
    code = "".join(random.choices(string.digits, k=8))
    return code, code

# ─── Handlers ──────────────────────────────────────────
def is_allowed(user_id: int) -> bool:
    return not ALLOWED_IDS or user_id in ALLOWED_IDS

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text("⛔ غير مصرح لك باستخدام هذا البوت.")
        return ConversationHandler.END

    ctx.user_data.clear()
    await update.message.reply_text("⏳ جاري جلب الباقات من اللوحة...")
    packages = get_packages()

    if not packages:
        packages = [
            {"id": "3_months_w_ALL_CHANNEL",  "name": "3 months w ALL CHANNEL"},
            {"id": "1_month_w_ALL_CHANNEL",   "name": "1 month w ALL CHANNEL"},
            {"id": "6_months_w_ALL_CHANNEL",  "name": "6 months w ALL CHANNEL"},
            {"id": "12_months_w_ALL_CHANNEL", "name": "12 months w ALL CHANNEL"},
        ]

    ctx.user_data["packages"] = packages

    buttons = [
        [InlineKeyboardButton(f"📦 {p['name']}", callback_data=f"pkg_{p['id']}")]
        for p in packages
    ]
    await update.message.reply_text(
        "🎬 *إنشاء اشتراكات IPTV*\n\n*الخطوة 1/3 — اختر الباقة:*",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return CHOOSE_PACKAGE

async def choose_package(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    pkg_id   = query.data.replace("pkg_", "")
    packages = ctx.user_data.get("packages", [])
    pkg_name = next((p["name"] for p in packages if str(p["id"]) == pkg_id), pkg_id)

    ctx.user_data["package_id"]   = pkg_id
    ctx.user_data["package_name"] = pkg_name

    buttons = [
        [
            InlineKeyboardButton("1 شهر",  callback_data="dur_1"),
            InlineKeyboardButton("3 أشهر", callback_data="dur_3"),
        ],
        [
            InlineKeyboardButton("6 أشهر", callback_data="dur_6"),
            InlineKeyboardButton("12 شهر", callback_data="dur_12"),
        ],
    ]
    await query.edit_message_text(
        f"✅ الباقة: *{pkg_name}*\n\n*الخطوة 2/3 — اختر مدة الاشتراك:*",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return CHOOSE_DURATION

async def choose_duration(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    duration = int(query.data.replace("dur_", ""))
    ctx.user_data["duration"] = duration

    labels = {1: "شهر واحد", 3: "3 أشهر", 6: "6 أشهر", 12: "سنة كاملة"}

    buttons = [
        [
            InlineKeyboardButton("5",  callback_data="cnt_5"),
            InlineKeyboardButton("10", callback_data="cnt_10"),
            InlineKeyboardButton("15", callback_data="cnt_15"),
        ],
        [
            InlineKeyboardButton("20", callback_data="cnt_20"),
            InlineKeyboardButton("25", callback_data="cnt_25"),
            InlineKeyboardButton("50", callback_data="cnt_50"),
        ],
        [InlineKeyboardButton("✏️ أدخل عدداً مخصصاً", callback_data="cnt_custom")],
    ]
    await query.edit_message_text(
        f"✅ الباقة: *{ctx.user_data['package_name']}*\n"
        f"✅ المدة: *{labels.get(duration, f'{duration} أشهر')}*\n\n"
        f"*الخطوة 3/3 — كم عدد الاشتراكات؟*",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode="Markdown"
    )
    return CHOOSE_COUNT

async def choose_count(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "cnt_custom":
        await query.edit_message_text(
            f"✅ الباقة: *{ctx.user_data['package_name']}*\n"
            f"✅ المدة: *{ctx.user_data['duration']} شهر*\n\n"
            "✏️ *أرسل العدد المطلوب (1-100):*",
            parse_mode="Markdown"
        )
        return CHOOSE_COUNT

    count = int(query.data.replace("cnt_", ""))
    await query.edit_message_text(
        f"⏳ جاري إنشاء *{count}* اشتراك...",
        parse_mode="Markdown"
    )
    await do_create(update, ctx, count)
    return ConversationHandler.END

async def choose_count_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        count = int(update.message.text.strip())
        if not 1 <= count <= 100:
            raise ValueError
    except ValueError:
        await update.message.reply_text("⚠️ أرسل رقماً صحيحاً بين 1 و 100.")
        return CHOOSE_COUNT

    await update.message.reply_text(f"⏳ جاري إنشاء *{count}* اشتراك...", parse_mode="Markdown")
    await do_create(update, ctx, count)
    return ConversationHandler.END

async def do_create(update: Update, ctx: ContextTypes.DEFAULT_TYPE, count: int):
    pkg_id   = ctx.user_data["package_id"]
    pkg_name = ctx.user_data["package_name"]
    duration = ctx.user_data["duration"]

    lines   = []
    success = 0
    failed  = 0

    for _ in range(count):
        user, pwd = gen_credentials()
        res = create_user(user, pwd, pkg_id, duration)
        if "error" not in str(res).lower():
            lines.append(f"Username : {user}  Password : {pwd}")
            success += 1
        else:
            lines.append(f"❌ فشل — {res}")
            failed += 1

    users_block = "\n".join(lines)
    chat_id     = update.effective_chat.id

    header = (
        f"✅ *تم إنشاء {success} اشتراك*"
        + (f"  |  ❌ فشل {failed}" if failed else "")
        + f"\n📦 {pkg_name}  •  ⏱ {duration} شهر\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
    )

    full_msg = header + f"```\n{users_block}\n```"

    if len(full_msg) > 4000:
        await ctx.bot.send_message(chat_id, header, parse_mode="Markdown")
        chunk_size = 20
        for i in range(0, len(lines), chunk_size):
            chunk = "\n".join(lines[i:i+chunk_size])
            await ctx.bot.send_message(chat_id, f"```\n{chunk}\n```", parse_mode="Markdown")
    else:
        await ctx.bot.send_message(chat_id, full_msg, parse_mode="Markdown")

    await ctx.bot.send_message(chat_id, "🔄 لإنشاء اشتراكات جديدة اضغط /start")

async def cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ تم الإلغاء. اضغط /start للبدء من جديد.")
    return ConversationHandler.END

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSE_PACKAGE:  [CallbackQueryHandler(choose_package,  pattern="^pkg_")],
            CHOOSE_DURATION: [CallbackQueryHandler(choose_duration, pattern="^dur_")],
            CHOOSE_COUNT: [
                CallbackQueryHandler(choose_count, pattern="^cnt_"),
                MessageHandler(filters.TEXT & ~filters.COMMAND, choose_count_text),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv)
    print("🤖 البوت يعمل...")
    app.run_polling()

if __name__ == "__main__":
    main()
