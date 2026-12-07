import os
import logging
import asyncio
import threading
import yt_dlp
from flask import Flask
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
DOWNLOAD_DIR = "downloads"
MAX_TELEGRAM_MB = 49

web_app = Flask(__name__)


@web_app.route("/")
def home():
    return "Méé Ñĝé baby's TikTok HD Bot is running!"


def run_web():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return
    await update.message.reply_text(
        "မင်္ဂလာပါ Méé Ñĝé baby လေးရေ ❤️\n\n"
        "ဒီ Bot လေးကို Méé Ñĝé baby အတွက် ကိုကို သီးသန့်လုပ်ပေးထားတာပါ။\n"
        "TikTok ဗီဒီယို Link ပို့ပေးလိုက်နော်... ရနိုင်သမျှ အကြည်လင်ဆုံး MP4 ဗီဒီယိုကို ဒေါင်းလုဒ်ဆွဲပေးမယ်။"
    )


def download_tiktok_video(url: str, chat_id: int) -> str:
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    output_template = os.path.join(DOWNLOAD_DIR, f"{chat_id}_%(id)s.%(ext)s")

    ydl_opts = {
        "outtmpl": output_template,
        "format": "best[ext=mp4]/best",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)

        if os.path.exists(filename):
            return filename

        base_prefix = os.path.splitext(filename)[0]
        for fname in os.listdir(DOWNLOAD_DIR):
            full_path = os.path.join(DOWNLOAD_DIR, fname)
            if full_path.startswith(base_prefix) and os.path.isfile(full_path):
                return full_path

        raise FileNotFoundError("Downloaded video file not found.")


def is_valid_tiktok_url(text: str) -> bool:
    lowered = text.lower()
    return (
        lowered.startswith(("http://", "https://"))
        and ("tiktok.com" in lowered or "vm.tiktok.com" in lowered or "vt.tiktok.com" in lowered)
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    if not is_valid_tiktok_url(text):
        await update.message.reply_text("Méé Ñĝé baby လေးရေ... မှန်ကန်တဲ့ TikTok Link လေး ပို့ပေးနော် ❤️")
        return

    status_msg = await update.message.reply_text(
        "Méé Ñĝé baby အတွက် ဗီဒီယိုလေး ဒေါင်းလုဒ်ဆွဲနေပါတယ်... ခဏစောင့်နော် ❤️"
    )
    file_path = None

    try:
        file_path = await asyncio.to_thread(
            download_tiktok_video, text, update.effective_chat.id
        )

        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if size_mb > MAX_TELEGRAM_MB:
            await status_msg.edit_text(
                f"ဗီဒီယို ဖိုင်ဆိုဒ် ({size_mb:.1f} MB) က Telegram Bot ပို့နိုင်တဲ့ ပမာဏထက် ကျော်လွန်နေပါတယ် baby။"
            )
            return

        with open(file_path, "rb") as video_file:
            await update.message.reply_video(
                video=video_file,
                caption="Méé Ñĝé baby အတွက် ကိုကိုလုပ်ပေးထားတဲ့ Bot လေးက ဒေါင်းလုဒ်ဆွဲပေးပြီးပါပြီ ❤️",
                supports_streaming=True,
            )
        await status_msg.delete()

    except Exception as e:
        logger.exception("Error downloading video: %s", e)
        await status_msg.edit_text(
            "ဒေါင်းလုဒ်ဆွဲရာတွင် အမှားအယွင်းရှိနေပါတယ် baby။ Link ကို ပြန်စစ်ပေးနော်။"
        )

    finally:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError as cleanup_err:
                logger.warning("Failed to remove temp file %s: %s", file_path, cleanup_err)


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is not set.")

    threading.Thread(target=run_web, daemon=True).start()

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot starting...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
