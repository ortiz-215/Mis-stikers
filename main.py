import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

# Mini servidor para que Render gratis no se queje de "No open ports"
def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Bot vivo")
        def log_message(self, *args):
            pass
    HTTPServer(("0.0.0.0", port), H).serve_forever()

threading.Thread(target=keep_alive, daemon=True).start()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Mándame un video y te lo convierto en stickers animados de 3 segundos 🔥")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Recibido, lo estoy convirtiendo a stickers...")
    file = await update.message.video.get_file()
    await file.download_to_drive("input.mp4")

    # Corta en pedazos de 3 seg y los convierte a .webm 512x512 para sticker
    subprocess.run([
        "ffmpeg", "-y", "-i", "input.mp4",
        "-vf", "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2,fps=30",
        "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "30",
        "-an",
        "-segment_time", "3", "-f", "segment", "-reset_timestamps", "1",
        "sticker%03d.webm"
    ], check=False)

    for f in sorted(os.listdir(".")):
        if f.startswith("sticker") and f.endswith(".webm"):
            try:
                await update.message.reply_sticker(sticker=open(f, "rb"))
            except Exception:
                # Si Telegram no lo acepta como sticker, lo manda como video para que lo guardes
                await update.message.reply_document(document=open(f, "rb"), caption=f"Sticker {f} - guárdalo y súbelo a @Stickers")
            os.remove(f)

    if os.path.exists("input.mp4"):
        os.remove("input.mp4")

    await update.message.reply_text("Listo ✅ Ya tienes tus stickers. Guárdalos y súbelos a @Stickers con /newvideo para crear tu pack.")

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.VIDEO, handle_video))
app.run_polling()
