import os
import re
import threading
from flask import Flask
import telebot

app = Flask(__name__)

@app.route('/')
def home():
    return "WhatsApp Bold Formatter Bot is running!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

TOKEN = os.environ.get("TELEGRAM_TOKEN")
bot = telebot.TeleBot(TOKEN)

def format_bold_in_full_text(text, entities):
    if not text:
        return ""
    
    entities = entities or []
    bold_entities = sorted(
        [e for e in entities if e.type == 'bold'],
        key=lambda x: x.offset,
        reverse=True
    )
    
    if bold_entities:
        # שימוש ב-UTF-16 כדי לשמור על דיוק מוחלט גם כשיש אימוג'ים בפוסט
        utf16_bytes = text.encode('utf-16-le')
        for entity in bold_entities:
            start_byte = entity.offset * 2
            end_byte = (entity.offset + entity.length) * 2
            bold_part = utf16_bytes[start_byte:end_byte].decode('utf-16-le')
            
            stripped = bold_part.strip()
            if stripped:
                leading_spaces = bold_part[:len(bold_part) - len(bold_part.lstrip())]
                trailing_spaces = bold_part[len(bold_part.rstrip()):]
                replacement = f"{leading_spaces}*{stripped}*{trailing_spaces}".encode('utf-16-le')
                utf16_bytes = utf16_bytes[:start_byte] + replacement + utf16_bytes[end_byte:]
                
        text = utf16_bytes.decode('utf-16-le')
    else:
        # במקרה שהודבק טקסט גולמי עם שתי כוכביות (**טקסט**)
        text = re.sub(r'\*\*(.+?)\*\*', r'*\1*', text)
        
    return text

@bot.message_handler(commands=['start'])
def send_welcome(message):
    bot.reply_to(message, "היי! שלח או העבר אליי כל פוסט, ואחזיר לך את כל הפוסט מוכן לוואטסאפ עם כוכביות רק סביב החלקים המודגשים.")

@bot.message_handler(func=lambda message: True, content_types=['text', 'photo', 'video', 'document'])
def handle_message(message):
    if message.content_type == 'text':
        formatted = format_bold_in_full_text(message.text, message.entities)
    else:
        formatted = format_bold_in_full_text(message.caption, message.caption_entities)
        
    if formatted:
        bot.reply_to(message, formatted)

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling()
