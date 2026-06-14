import os
import logging
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest

import database as db
import handlers
import admin

load_dotenv()
TOKEN = os.getenv("TELEGRAM_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))

logging.basicConfig(level=logging.WARNING)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    print(f"✅ /start от {update.effective_user.id}")
    await handlers.start(update, context)

async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await admin.admin_menu(update, context)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await handlers.help_command(update, context)

async def approve_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        oid = int(update.message.text.split('_')[1])
        await admin.approve_order(update, context, oid)
    except:
        pass

async def reject_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    try:
        oid = int(update.message.text.split('_')[1])
        await admin.reject_order(update, context, oid)
    except:
        pass

async def any_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    
    user_id = update.effective_user.id
    admin_id = context.bot_data.get('admin_id')
    
    if user_id == admin_id:
        await admin.handle_admin_message(update, context)
    else:
        await handlers.handle_message(update, context)

def main():
    db.init_db()
    
    print("\n" + "="*60)
    print("🚀 FAST CLUB БОТ ЗАПУЩЕН!")
    print("="*60)
    print(f"Admin ID: {ADMIN_ID}")
    print(f"Бот: @fast_club_ufa_bot")
    print("📍 Нажмите Ctrl+C для остановки")
    print("="*60 + "\n")
    
    request = HTTPXRequest(connect_timeout=60, read_timeout=60)
    app = Application.builder().token(TOKEN).request(request).build()
    app.bot_data['admin_id'] = ADMIN_ID
    
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("approve", approve_cmd))
    app.add_handler(CommandHandler("reject", reject_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, any_message))
    
    print("⏳ Ожидаю сообщений...\n")
    
    try:
        app.run_polling()
    except KeyboardInterrupt:
        print("\n✅ БОТ ОСТАНОВЛЕН")

if __name__ == '__main__':
    main()