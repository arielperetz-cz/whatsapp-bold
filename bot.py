import os
import re
import threading
from flask import Flask
import telebot

app = Flask(__name__)

@app.route('/')
def home():
    return "WhatsApp Bold Extractor Bot is running!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

TOKEN = os.environ.get("TELEGRAM_TOKEN")
bot = telebot.TeleBot(TOKEN)

def extract_bold_only(text, entities):
    if not text:
        return ""
    
    results = []
    entities = entities or []
    
    bold_entities = sorted(
        [e for e in entities if e.type == 'bold'],
        key=lambda x: x.offset
    )
    
    if bold_entities:
        # המרה ל-UTF-16 כדי למנוע סטייה במיקום כשיש אימוג'ים בהודעה
        utf16_bytes = text.encode('utf-16-le')
        for entity in bold_entities:
            start_byte = entity.offset * 2
            end_byte = (entity.offset + entity.length) * 2
            bold_part = utf16_bytes[start_byte:end_byte].decode('utf-16-le').strip()
            if bold_part:
                results.append(f"*{bold_part}*")
    else:
        # חילוץ במקרה שהודבק טקסט גולמי עם שתי כוכביות (**טקסט**)
        matches = re.findall(r'\*\*(.+?)\*\*', text)
        for match in matches:
            cleaned = match.strip()
            if cleaned:
                results.append(f"*{cleaned}*")
                
    return "\n".join(results)

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "היי! שלח או העבר אליי כל הודעה, ואשלוף ממנה רק את הקטעים המודגשים עם כוכביות מוכנות לוואטסאפ.")

@bot.message_handler(func=lambda message: True, content_types=['text', 'photo', 'video', 'document'])
def handle_message(message):
    if message.content_type == 'text':
        extracted = extract_bold_only(message.text, message.entities)
    else:
        extracted = extract_bold_only(message.caption, message.caption_entities)
        
    if extracted:
        bot.reply_to(message, extracted)
    else:
        bot.reply_to(message, "לא נמצאו קטעים מודגשים בהודעה הזו.")

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling()
