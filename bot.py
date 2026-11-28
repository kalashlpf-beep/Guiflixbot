import os
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.channel_post
    if msg:
        await msg.reply_text("Transfère-moi une vidéo de ton canal, je te donne le lien pour GuiFlix.")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.channel_post
    if not msg:
        return
    video = msg.video or msg.document
    if not video:
        return

    title = msg.caption or "Ma vidéo GuiFlix"

    # On prend d'où vient la vidéo, pas la vidéo elle-même
    # Comme ça pas de limite de 20 Mo, pas de téléchargement, pas de coupure
    chat = msg.forward_from_chat
    msg_id = msg.forward_from_message_id

    if not chat or not msg_id:
        await msg.reply_text("⚠️ Transfère la vidéo directement depuis ton canal GUI FLIX, pas en l'envoyant comme un nouveau fichier. Sinon je ne peux pas retrouver le lien.")
        return

    # Lien Telegram du message d'origine
    if chat.username:
        # Canal public
        post_id = f"{chat.username}/{msg_id}"
        tme_link = f"https://t.me/{chat.username}/{msg_id}"
    else:
        # Canal privé : on enlève le -100
        clean_id = str(chat.id).replace("-100", "")
        post_id = f"c/{clean_id}/{msg_id}"
        tme_link = f"https://t.me/c/{clean_id}/{msg_id}"

    # Code à coller dans ton site GuiFlix - c'est Telegram lui-même qui affiche la vidéo
    html = f'<script async src="https://telegram.org/js/telegram-widget.js?22" data-telegram-post="{post_id}" data-width="100%"></script>'

    text = f"✅ {title}\n\n🔗 LIEN :\n{tme_link}\n\n🧩 HTML à coller dans GuiFlix :\n{html}\n\n💡 Astuce : ce lien marche même pour 1h, car on ne télécharge rien."
    await msg.reply_text(text)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.ALL, handle_video))
    app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST & (filters.VIDEO | filters.Document.ALL), handle_video))
    app.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"GuiFlix Bot is running")
    def log_message(self, *a): pass

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), H).serve_forever()

if __name__ == "__main__":
    threading.Thread(target=keep_alive, daemon=True).start()
    asyncio.set_event_loop(asyncio.new_event_loop())
    main()
