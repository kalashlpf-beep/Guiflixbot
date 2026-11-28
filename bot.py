import os
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ChannelPostHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.channel_post
    if msg:
        await msg.reply_text("Envoie-moi une vidéo, je te donne le code pour GuiFlix.")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.channel_post
    if not msg:
        return
    video = msg.video or msg.document
    if not video:
        await msg.reply_text("Je n'ai pas trouvé de vidéo.")
        return
    title = msg.caption or "Ma vidéo IA"
    file = await video.get_file()
    # CORRECTION ICI : file.file_path est déjà le lien complet
    if file.file_path.startswith("http"):
        direct_link = file.file_path
    else:
        direct_link = f"https://api.telegram.org/file/bot{TOKEN}/{file.file_path}"
    
    html = f'<video controls width="100%"><source src="{direct_link}" type="video/mp4"></video>'
    text = f"✅ {title}\n\n🔗 LIEN:\n{direct_link}\n\n🧩 HTML:\n{html}"
    await msg.reply_text(text)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.ALL, handle_video))
    app.add_handler(ChannelPostHandler(filters.VIDEO | filters.Document.ALL, handle_video))
    app.run_polling()

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"GuiFlix Bot is running")
        def log_message(self, *a): pass
    HTTPServer(("0.0.0.0", port), H).serve_forever()

if __name__ == "__main__":
    threading.Thread(target=keep_alive, daemon=True).start()
    asyncio.set_event_loop(asyncio.new_event_loop())
    main()
