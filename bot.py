import json, os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN") or os.environ["TELEGRAM_BOT_TOKEN"]
with open("movies.json", encoding="utf-8") as f:
    MOVIES = json.load(f)


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Kino Top ishlayapti")

    def log_message(self, *a):
        pass


threading.Thread(
    target=lambda: HTTPServer(
        ("0.0.0.0", int(os.environ.get("PORT", 10000))), H
    ).serve_forever(),
    daemon=True,
).start()


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! 🎬 Kino Topga xush kelibsiz.\n"
        "Kinoning kodini yozing, masalan: 101"
    )


async def code(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    movie = MOVIES.get(update.message.text.strip())
    if not movie:
        await update.message.reply_text(
            "Bunday kod topilmadi. Kodni tekshirib qayta yozing."
        )
        return
    await update.message.reply_video(
        video=movie["file_id"],
        caption=f"🎬 {movie['title']}",
    )


async def admin_file(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    admin_id = os.environ.get("ADMIN_CHAT_ID", "")
    if str(update.effective_user.id) != str(admin_id):
        return
    media = update.message.video or update.message.document
    if media:
        await update.message.reply_text(
            f"file_id:\n{media.file_id}\n\n"
            "Shu kodni Momo'ga yuboring, kinoni botga joylaydi."
        )


app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, code))
app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, admin_file))
app.run_polling()
