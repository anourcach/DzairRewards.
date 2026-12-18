
import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8574497820

DB = sqlite3.connect("users.db", check_same_thread=False)
DB.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    referred_by INTEGER,
    referrals INTEGER DEFAULT 0,
    points INTEGER DEFAULT 0
)
""")
DB.commit()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid = user.id

    DB.execute(
        "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
        (uid,)
    )

    if context.args:
        try:
            referrer = int(context.args[0])
            if referrer != uid:
                cur = DB.execute(
                    "SELECT user_id FROM users WHERE user_id=?",
                    (uid,)
                )
                if cur.fetchone():
                    DB.execute(
                        "UPDATE users SET referred_by=? "
                        "WHERE user_id=? AND referred_by IS NULL",
                        (referrer, uid)
                    )
        except ValueError:
            pass

    DB.commit()

    keyboard = [
        [InlineKeyboardButton("🔗 رابط الإحالة", callback_data="invite")],
        [InlineKeyboardButton("📊 إحصائياتي", callback_data="stats")],
        [InlineKeyboardButton("ℹ️ المساعدة", callback_data="help")]
    ]

    await update.message.reply_text(
        f"🎁 أهلاً {user.first_name} في Dzair Rewards!\n\n"
        "ادعُ أصدقاءك وتابع إحالاتك ومكافآتك.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    uid = query.from_user.id

    if query.data == "invite":
        bot = await context.bot.get_me()
        link = f"https://t.me/{bot.username}?start={uid}"
        await query.message.reply_text(
            f"🔗 رابط الإحالة الخاص بك:\n{link}"
        )

    elif query.data == "stats":
        row = DB.execute(
            "SELECT referrals, points FROM users WHERE user_id=?",
            (uid,)
        ).fetchone()

        if row:
            await query.message.reply_text(
                f"📊 إحصائياتك\n"
                f"الإحالات: {row[0]}\n"
                f"النقاط: {row[1]}"
            )

    elif query.data == "help":
        await query.message.reply_text(
            "ادعُ أصدقاءك باستخدام رابط الإحالة الخاص بك."
        )



async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ غير مسموح لك.")
        return

    total = DB.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    referrals = DB.execute("SELECT SUM(referrals) FROM users").fetchone()[0] or 0
    points = DB.execute("SELECT SUM(points) FROM users").fetchone()[0] or 0

    await update.message.reply_text(
        f"👑 لوحة الإدارة\n\n"
        f"👥 المستخدمون: {total}\n"
        f"🔗 الإحالات: {referrals}\n"
        f"⭐ النقاط: {points}"
    )


def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN غير مضبوط")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CallbackQueryHandler(buttons))
    print("Dzair Rewards Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()

