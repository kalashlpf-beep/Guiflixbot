import os
import asyncio
import threading
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")
BASE_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://guiflixbot-web.onrender.com").rstrip("/")

# On garde juste l'ID de la vidéo, pas la vidéo elle-même
# Comme ça même 1h, 2h, ça passe, on ne télécharge pas
VIDEOS = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.channel_post
    if msg:
        await msg.reply_text("Envoie-moi une vidéo (même transférée, même 1h), je te donne le lien pour GuiFlix.")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.channel_post
    if not msg:
        return
    video = msg.video or msg.document
    if not video:
        return

    title = msg.caption or "Ma vidéo GuiFlix"
    # On ne télécharge PAS, on garde juste l'ID
    file_id = video.file_id
    VIDEOS[video.file_unique_id] = file_id

    # Lien PROPRE, sans secret, pour ton site
    proxy_link = f"{BASE_URL}/video/{video.file_unique_id}"
    html = f'<video controls width="100%"><source src="{proxy_link}" type="video/mp4"></video>'
    iframe = f'<iframe src="{proxy_link}" width="100%" height="400" allowfullscreen></iframe>'

    text = f"✅ {title}\n\n🔗 LIEN pour ton site:\n{proxy_link}\n\n🧩 HTML à coller dans GuiFlix:\n{html}"
    await msg.reply_text(text)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.ALL, handle_video))
    app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST & (filters.VIDEO | filters.Document.ALL), handle_video))
    # drop_pending_updates = évite le Conflict quand tu redémarres
    app.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        # Page d'accueil
        if self.path == "/" or self.path == "":
            self.send_response(200); self.end_headers()
            self.wfile.write(b"GuiFlix Bot is running")
            return

        # /video/XXX -> on va chercher la vidéo chez Telegram et on la renvoie, sans la couper
        if self.path.startswith("/video/"):
            unique_id = self.path.split("/video/")[1].split("?")[0]
            file_id = VIDEOS.get(unique_id)
            if not file_id:
                self.send_response(404); self.end_headers()
                self.wfile.write(b"Video non trouvee, renvoie-la au bot")
                return
            try:
                # 1. On demande à Telegram où est le fichier, côté serveur
                import json
                url = f"https://api.telegram.org/bot{TOKEN}/getFile?file_id={urllib.parse.quote(file_id)}"
                with urllib.request.urlopen(url) as r:
                    data = json.loads(r.read())
                file_path = data["result"]["file_path"]
                telegram_url = f"https://api.telegram.org/file/bot{TOKEN}/{file_path}"

                # 2. On redirige ton site vers Telegram, sans montrer le secret dans ton code HTML
                self.send_response(302)
                self.send_header("Location", telegram_url)
                self.end_headers()
                return
            except Exception as e:
                self.send_response(500); self.end_headers()
                self.wfile.write(f"Erreur: {e}".encode())
                return

        self.send_response(404); self.end_headers()

    def log_message(self, *a): pass

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), H).serve_forever()

if __name__ == "__main__":
    threading.Thread(target=keep_alive, daemon=True).start()
    asyncio.set_event_loop(asyncio.new_event_loop())
    main()
