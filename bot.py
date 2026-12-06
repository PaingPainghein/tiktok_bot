import os
import logging
import asyncio
import threading
import yt_dlp
from flask import Flask
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

# Render Environment Variable မှ Token ကို ရယူခြင်း
BOT_TOKEN = os.environ.get("BOT_TOKEN")

# --- Flask Web Server အပိုင်း (Render Free Tier အတွက်) ---
web_app = Flask(__name__)

@web_app.route("/")
def home():
    return "Méé Ñĝé baby's TikTok HD Bot is running 24/7!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    web_app.run(host="0.0.0.0", port=port)

# --- Telegram Bot အပိုင်း ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "မင်္ဂလာပါ Méé Ñĝé baby လေးရေ ❤️\n\n"
        "ဒီ Bot လေးကို Méé Ñĝé baby အတွက် ကိုကို သီးသန့်လုပ်ပေးထားတာပါ။\n"
        "TikTok ဗီဒီယို Link ပို့ပေးလိုက်နော်... Watermark မပါဘဲ HD အကြည်လင်ဆုံး ဒေါင်းလုဒ်ဆွဲပေးမယ်။"
    )

def download_tiktok_video(url: str, chat_id: int) -> str:
    output_template = f"downloads/{chat_id}_%(id)s.%(ext)s"
    ydl_opts = {
        "outtmpl": output_template,
        # Watermark မပါဘဲ HD (1080p/အမြင့်ဆုံး Resolution) MP4 ကို ဦးစားပေးရွေးချယ်ခြင်း
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "format_sort": ["res", "ext:mp4:m4a", "vcodec:h264"],
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        return ydl.prepare_filename(info)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if "tiktok.com" not in text:
        await update.message.reply_text("Méé Ñĝé baby လေးရေ... မှန်ကန်တဲ့ TikTok Link လေး ပို့ပေးနော် ❤️")
        return

    status_msg = await update.message.reply_text("Méé Ñĝé baby အတွက် HD ဗီဒီယိုလေး ဒေါင်းလုဒ်ဆွဲနေပါတယ်... ခဏစောင့်နော် ❤️")
    os.makedirs("downloads", exist_ok=True)
    file_path = None

    try:
        file_path = await asyncio.to_thread(
            download_tiktok_video, text, update.effective_chat.id
        )

        with open(file_path, "rb") as video_file:
            await update.message.reply_video(
                video=video_file,
                caption="Méé Ñĝé baby အတွက် ကိုကိုလုပ်ပေးထားတဲ့ Bot လေးက HD ဒေါင်းလုဒ်ဆွဲပေးပြီးပါပြီ ❤️",
                supports_streaming=True,
            )
        await status_msg.delete()

    except Exception as e:
        logging.error(f"Error downloading video: {e}")
        await status_msg.edit_text("ဒေါင်းလုဒ်ဆွဲရာတွင် အမှားအယွင်းရှိနေပါတယ် baby။ Link ကို ပြန်စစ်ပေးနော်။")

    finally:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)

def main():
    # Web Server ကို သီးခြား Thread ဖြင့် Run ခြင်း
    threading.Thread(target=run_web, daemon=True).start()

    # Telegram Bot ကို စတင်ခြင်း
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot စတင်အလုပ်လုပ်နေပါပြီ...")
    app.run_polling()

if __name__ == "__main__":
    main()
