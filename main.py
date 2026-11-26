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
    await update.message.reply_text("Mándame un video y te lo corto en clips de 12 segundos")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Recibido, lo estoy cortando...")
    file = await update.message.video.get_file()
    await file.download_to_drive("input.mp4")
    subprocess.run(["ffmpeg", "-i", "input.mp4", "-c", "copy", "-map", "0", "-segment_time", "12", "-f", "segment", "-reset_timestamps", "1", "clip%03d.mp4"], check=False)
    for f in sorted(os.listdir(".")):
        if f.startswith("clip") and f.endswith(".mp4"):
            await update.message.reply_video(video=open(f, "rb"), caption=f"Clip {f}")
            os.remove(f)
    os.remove("input.mp4")

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.VIDEO, handle_video))
app.run_polling()
