
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
    ConversationHandler
)
from dotenv import load_dotenv
import os

# --- بارگذاری متغیرها ---
load_dotenv()

# --- تنظیمات ---
TELEGRAM_TOKEN = os.getenv("8032145996:AAG5D9L3AKHqVk070SatSvIvThWUVe559dg")
DEEPSEEK_API_KEY = os.getenv("sk-dfe9a8fdb8e64f61b2598139163d09c0")
DEEPSEEK_URL = "https://api.deepseek.com/v1/chat/completions"

# --- وضعیت‌های مکالمه ---
NAME, PHONE, DATE, TIME = range(4)

# --- داده‌های موقت ---
user_data = {}

# --- زمان‌بندی ---
DAYS = ["شنبه", "یکشنبه", "دوشنبه", "سه‌شنبه", "چهارشنبه"]
TIMES = ["09:00", "10:30", "14:00", "15:30", "17:00"]

# --- پاسخ هوشمندانه با DeepSeek ---
def get_deepseek_response(prompt: str) -> str:
    headers = {
        "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 300,
        "temperature": 0.7
    }
    try:
        response = requests.post(DEEPSEEK_URL, headers=headers, json=data)
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"متاسفم، در حال حاضر نمی‌توانم پاسخ بدهم. لطفاً بعداً دوباره تلاش کنید. خطا: {str(e)}"

# --- /start ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    welcome_msg = (
        f"سلام {user.first_name} عزیز!\n"
        "به مرکز مشاوره روانشناسی خوش آمدید.\n\n"
        "برای دریافت نوبت، لطفاً اطلاعات زیر رو وارد کنید:\n"
        "1. نام و نام خانوادگی\n"
        "2. شماره تماس\n"
        "3. روز و ساعت مورد نظر\n\n"
        "اگر سوالی داری، فقط بپرس!"
    )
    await update.message.reply_text(welcome_msg)
    return NAME

# --- دریافت نام ---
async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_data[update.effective_user.id] = {"name": update.message.text}
    await update.message.reply_text("ممنون! لطفاً شماره تماس خود را وارد کنید:")
    return PHONE

# --- دریافت شماره تماس ---
async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_data[user_id]["phone"] = update.message.text

    keyboard = [[InlineKeyboardButton(day, callback_data=f"day_{day}")] for day in DAYS]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("لطفاً روز مورد نظر خود را انتخاب کنید:", reply_markup=reply_markup)
    return DATE

# --- انتخاب روز ---
async def select_day(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    day = query.data.split("_")[1]
    user_id = update.effective_user.id
    user_data[user_id]["day"] = day

    keyboard = [[InlineKeyboardButton(t, callback_data=f"time_{t}")] for t in TIMES]
    keyboard.append([InlineKeyboardButton("بازگشت", callback_data="back")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(f"روز {day} انتخاب شد.\nحالا ساعت مورد نظر را انتخاب کنید:", reply_markup=reply_markup)
    return TIME

# --- انتخاب ساعت و تأیید ---
async def select_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    time = query.data.split("_")[1]

    if time == "back":
        return await start(update, context)

    user_id = update.effective_user.id
    user_data[user_id]["time"] = time
    data = user_data[user_id]

    confirmation = (
        "✅ نوبت شما با موفقیت ثبت شد!\n\n"
        f"نام: {data['name']}\n"
        f"شماره تماس: {data['phone']}\n"
        f"روز: {data['day']}\n"
        f"ساعت: {data['time']}\n\n"
        "لطفاً 10 دقیقه قبل از ساعت مراجعه کنید.\n"
        "در صورت عدم حضور، نوبت لغو خواهد شد."
    )
    await query.edit_message_text(confirmation)
    return ConversationHandler.END

# --- پاسخ به سوالات عمومی با DeepSeek ---
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_message = update.message.text

    # اگر در حال ثبت نوبت باشه، سوال نپرسه
    if user_id in user_data and 'time' not in user_data[user_id]:
        return

    response = get_deepseek_response(user_message)
    await update.message.reply_text(f"🤖 {response}")

# --- اجرای اصلی ---
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
            DATE: [CallbackQueryHandler(select_day)],
            TIME: [CallbackQueryHandler(select_time)],
        },
        fallbacks=[CommandHandler("start", start)]
    )

    app.add_handler(conv_handler)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("ربات در حال اجراست... 🚀")
    app.run_polling()

if __name__ == "__main__":
    main()