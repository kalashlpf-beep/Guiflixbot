import os
import hashlib
import mimetypes
from aiohttp import web
from pyrogram import Client, filters, idle
from pyrogram.types import Message

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
BASE_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://guiflixbot-web.onrender.com").rstrip("/")

def make_hash(chat_id, msg_id):
    raw = f"{chat_id}:{msg_id}:{BOT_TOKEN}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]

app = Client("guiflixbot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

@app.on_message(filters.command("start"))
async def start(client, message: Message):
    await message.reply_text("Envoie-moi une vidéo, même transférée, même privée, même 1h. Je te donne le lien pour GuiFlix.")

@app.on_message()
async def debug_all(client, message: Message):
    print(f"MSG RECU de {message.chat.id}: {message.text}", flush=True)

@app.on_message(filters.video | filters.document | filters.audio)
async def handle_file(client, message: Message):
    media = message.video or message.document or message.audio
    if not media:
        return
    chat_id = message.chat.id
    msg_id = message.id
    file_name = getattr(media, "file_name", None) or "video.mp4"
    file_name = file_name.replace(" ", "_")
    h = make_hash(chat_id, msg_id)
    link = f"{BASE_URL}/{chat_id}/{msg_id}/{file_name}?hash={h}"
    html = f'<video controls width="100%"><source src="{link}" type="video/mp4"></video>'
    await message.reply_text(f"✅ {file_name}\n\n🔗 LIEN :\n{link}\n\n🧩 HTML :\n{html}")

async def stream_handler(request):
    try:
        chat_id = int(request.match_info["chat_id"])
        msg_id = int(request.match_info["msg_id"])
        h = request.query.get("hash", "")
        if h != make_hash(chat_id, msg_id):
            return web.Response(text="Lien invalide", status=403)
        message = await app.get_messages(chat_id, msg_id)
        media = message.video or message.document or message.audio
        if not media:
            return web.Response(text="Fichier non trouvé", status=404)
        file_size = media.file_size
        file_name = request.match_info["filename"]
        mime = mimetypes.guess_type(file_name)[0] or "video/mp4"
        range_header = request.headers.get("Range", "")
        start = 0
        end = file_size - 1
        status = 200
        if range_header.startswith("bytes="):
            try:
                parts = range_header[6:].split("-")
                start = int(parts[0]) if parts[0] else 0
                if parts[1]:
                    end = int(parts[1])
                status = 206
            except:
                pass
        headers = {
            "Content-Type": mime,
            "Accept-Ranges": "bytes",
            "Content-Length": str(end - start + 1),
            "Content-Disposition": f'inline; filename="{file_name}"',
        }
        if status == 206:
            headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
        resp = web.StreamResponse(status=status, headers=headers)
        await resp.prepare(request)
        offset = start
        async for chunk in app.stream_media(message, chunk_size=1024*1024, offset=offset):
            if offset > end:
                break
            if offset + len(chunk) - 1 > end:
                chunk = chunk[:end - offset + 1]
            await resp.write(chunk)
            offset += len(chunk)
            if offset > end:
                break
        await resp.drain()
        return resp
    except Exception as e:
        return web.Response(text=f"Erreur: {e}", status=500)

async def index(request):
    return web.Response(text="GuiFlix Bot is running")

async def run_web():
    webapp = web.Application()
    webapp.router.add_get("/", index)
    webapp.router.add_get("/{chat_id}/{msg_id}/{filename}", stream_handler)
    runner = web.AppRunner(webapp)
    await runner.setup()
    port = int(os.environ.get("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    print(f"DEBUG API_ID={API_ID} HASH_LEN={len(API_HASH)} TOKEN_LEN={len(BOT_TOKEN)}", flush=True)
    try:
        import aiohttp
        async with aiohttp.ClientSession() as s:
            async with s.get(f"https://api.telegram.org/bot{BOT_TOKEN}/deleteWebhook?drop_pending_updates=true") as r:
                print(f"DELETE WEBHOOK: {await r.text()}", flush=True)
    except Exception as e:
        print(f"WEBHOOK ERR: {e}", flush=True)
    try:
        await app.start()
        me = await app.get_me()
        print(f"BOT CONNECTE : @{me.username} id={me.id}", flush=True)
    except Exception as e:
        print(f"ERREUR START BOT : {e}", flush=True)
        raise
    await run_web()
    print("WEB OK - BOT EN ATTENTE DE MESSAGES...", flush=True)
    await idle()
    await app.stop()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
