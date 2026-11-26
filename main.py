import os
import subprocess
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = os.environ.get("9179094364:AAFIXeWaxcQFVynBVwWqpPQoaAicCNsaLpw
")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Mándame un video y te lo corto en clips de 12 segundos 🔪")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Recibido, lo estoy cortando... ⏳")
    file = await update.message.video.get_file()
    await file.download_to_drive("input.mp4")

    # Cortar en clips de 12 seg con ffmpeg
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
