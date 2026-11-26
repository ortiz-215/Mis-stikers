import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("BOT_TOKEN")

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
    await update.message.reply_text("Mándame un video. Si es largo, pon en el caption desde qué segundo quieres, ej: 0, 9, 18, 27... Te doy 3 stickers de 3 seg 🔥")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Recibido, lo estoy convirtiendo...")
    try:
        caption = (update.message.caption or "0").strip()
        try:
            start_sec = int(float(caption))
        except:
            start_sec = 0

        if update.message.video:
            file = await update.message.video.get_file()
        elif update.message.document:
            file = await update.message.document.get_file()
        else:
            return

        await file.download_to_drive("input.mp4")

        subprocess.run([
            "ffmpeg", "-y", "-ss", str(start_sec), "-t", "9", "-i", "input.mp4",
            "-vf", "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2,fps=24",
            "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "35",
            "-deadline", "realtime", "-cpu-used", "5",
            "-an",
            "-segment_time", "3", "-f", "segment", "-reset_timestamps", "1",
            "sticker%03d.webm"
        ], capture_output=True, timeout=120)

        count = 0
        for f in sorted(os.listdir(".")):
            if f.startswith("sticker") and f.endswith(".webm"):
                count += 1
                await update.message.reply_document(document=open(f, "rb"), caption=f"Sticker {f} - desde el seg {start_sec}")
                os.remove(f)

        if os.path.exists("input.mp4"):
            os.remove("input.mp4")

        await update.message.reply_text(f"Listo ✅ Te hice {count} stickers desde el segundo {start_sec}. Si quieres más, manda el mismo video con caption {start_sec + 9} y te sigo dando.")

    except Exception as e:
        await update.message.reply_text(f"Se trabó: {e}")

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video))
app.run_polling()
