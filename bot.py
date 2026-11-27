import os
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Envoie-moi une vidéo, je te donne le code pour GuiFlix.")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.channel_post
    if not msg:
        return
    video = msg.video or msg.document
    if not video:
        return
    title = msg.caption or "Ma vidéo IA"
    file = await video.get_file()
    direct_link = f"https://api.telegram.org/file/bot{TOKEN}/{file.file_path}"
    html = f'<video controls width="100%"><source src="{direct_link}" type="video/mp4"></video>'
    text = f"✅ {title}\n\n🔗 LIEN:\n{direct_link}\n\n🧩 HTML:\n{html}"
    if update.channel_post:
        await context.bot.send_message(chat_id=update.channel_post.chat_id, text=text)
    else:
        await msg.reply_text(text)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video))
    app.add_handler(MessageHandler(filters.UpdateType.CHANNEL_POST & (filters.VIDEO | filters.Document.VIDEO), handle_video))
    app.run_polling()

if __name__ == "__main__":
    asyncio.set_event_loop(asyncio.new_event_loop())
    main()
