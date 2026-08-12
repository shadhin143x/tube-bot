import os
import logging
import yt_dlp
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# লগিং কনফিগারেশন (Render-এর Logs দেখার জন্য)
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# /start কমান্ড হ্যান্ডলার
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 হ্যালো! যেকোনো ইউটিউব ভিডিওর লিংক পাঠান, আমি আপনাকে সেটি ডাউনলোড করে দেব।"
    )

# ভিডিও ডাউনলোড ও পাঠানোর প্রধান ফাংশন
async def download_youtube_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text
    
    # লিংক ভ্যালিডেশন
    if "youtube.com" not in url and "youtu.be" not in url:
        await update.message.reply_text("❌ অনুগ্রহ করে একটি সঠিক ইউটিউব ভিডিও লিংক দিন!")
        return

    status_msg = await update.message.reply_text("⏳ ভিডিও ডাউনলোড প্রসেস করা হচ্ছে...")

    # yt-dlp এর সেটিংস
    ydl_opts = {
        'format': 'bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/best[ext=mp4]/best',
        'outtmpl': 'downloads/%(id)s.%(ext)s',
        'quiet': True,
        'max_filesize': 50 * 1024 * 1024  # ৫০ মেগাবাইটের বেশি ফাইল টেলিগ্রাম সাপোর্ট করে না
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

        await status_msg.edit_text("📤 ভিডিও টেলিগ্রামে আপলোড হচ্ছে...")

        # ভিডিও সেন্ড করা
        with open(filename, 'rb') as video_file:
            await update.message.reply_video(
                video=video_file,
                caption=f"🎬 **{info.get('title', 'YouTube Video')}**",
                parse_mode='Markdown'
            )

        # সার্ভার থেকে সাময়িক ফাইলটি ডিলেট করা
        if os.path.exists(filename):
            os.remove(filename)
        await status_msg.delete()

    except yt_dlp.utils.MaxDownloadsReached:
        await status_msg.edit_text("❌ ফাইলটি ৫০ MB-এর চেয়ে বড়। ফ্রি বট এপিআই দিয়ে ৫০ MB-এর বেশি ভিডিও পাঠানো যায় না।")
    except Exception as e:
        logging.error(f"Error: {e}")
        await status_msg.edit_text("❌ ভিডিওটি ডাউনলোড করা সম্ভব হয়নি! লিংকটি সঠিক কিনা চেক করুন।")

if __name__ == '__main__':
    # Render-এর Environment Variable থেকে BOT_TOKEN নেওয়া
    BOT_TOKEN = os.environ.get("BOT_TOKEN")
    
    if not BOT_TOKEN:
        print("Error: BOT_TOKEN পাওয়া যায়নি! Render Environment Variables চেক করুন।")
        exit(1)

    # ডাউনলোডের ফোল্ডার তৈরি
    if not os.path.exists('downloads'):
        os.makedirs('downloads')

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_youtube_video))
    
    print("YouTube Downloader Bot is running successfully...")
    app.run_polling()
