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
    await update.message.reply_text("Mándame un video CORTO (menos de 10 seg) y te lo convierto en 3 stickers animados 🔥")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Recibido, lo estoy convirtiendo a stickers...")
    try:
        # Acepta video normal o video mandado como archivo
        if update.message.video:
            file = await update.message.video.get_file()
        elif update.message.document:
            file = await update.message.document.get_file()
        else:
            await update.message.reply_text("Mándalo como video, no como video-mensaje redondo 🙏")
            return

        await file.download_to_drive("input.mp4")

        # Solo primeros 9 segundos, 3 stickers, codificación rápida
        result = subprocess.run([
            "ffmpeg", "-y", "-t", "9", "-i", "input.mp4",
            "-vf", "scale=512:512:force_original_aspect_ratio=decrease,pad=512:512:(ow-iw)/2:(oh-ih)/2,fps=24",
            "-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "35",
            "-deadline", "realtime", "-cpu-used", "5",
            "-an",
            "-segment_time", "3", "-f", "segment", "-reset_timestamps", "1",
            "sticker%03d.webm"
        ], capture_output=True, text=True, timeout=120)

        print("FFMPEG:", result.stdout, result.stderr)

        count = 0
        for f in sorted(os.listdir(".")):
            if f.startswith("sticker") and f.endswith(".webm"):
                count += 1
                await update.message.reply_document(document=open(f, "rb"), caption=f"Sticker {f}")
                os.remove(f)

        if os.path.exists("input.mp4"):
            os.remove("input.mp4")

        if count == 0:
            await update.message.reply_text("Falló la conversión 😔 Mándame un video más corto, de menos de 10 seg, y en vertical no tan pesado.")
        else:
            await update.message.reply_text(f"Listo ✅ Te hice {count} stickers. Guárdalos y súbelos a @Stickers con /newvideo")

    except Exception as e:
        print("ERROR:", e)
        await update.message.reply_text(f"Se trabó por esto: {e}. Mándame un video más corto.")

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.VIDEO | filters.Document.VIDEO, handle_video))
app.run_polling()
