from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes
import database as db

async def admin_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    admin_id = context.bot_data.get('admin_id')
    
    if user_id != admin_id:
        await update.message.reply_text("❌ <b>Доступ запрещён!</b>", parse_mode="HTML")
        return
    
    keyboard = [
        [KeyboardButton("➕ ДОБАВИТЬ ТОВАР")],
        [KeyboardButton("🗑️ УДАЛИТЬ ТОВАР")],
        [KeyboardButton("📋 ПЛАТЕЖИ")],
        [KeyboardButton("📊 СТАТИСТИКА")]
    ]
    
    await update.message.reply_text(
        "👨‍💼 <b>АДМИН-ПАНЕЛЬ</b>",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        parse_mode="HTML"
    )
    context.user_data['admin_state'] = "admin_menu"

async def handle_admin_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    
    user_id = update.effective_user.id
    admin_id = context.bot_data.get('admin_id')
    text = update.message.text
    admin_state = context.user_data.get('admin_state')
    
    if user_id != admin_id:
        return
    
    if text == "/admin":
        await admin_menu(update, context)
    elif text == "⬅️ НАЗАД":
        await admin_menu(update, context)
    elif text == "➕ ДОБАВИТЬ ТОВАР":
        await update.message.reply_text("📝 Название товара:", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True))
        context.user_data['admin_state'] = "add_name"
    elif text == "🗑️ УДАЛИТЬ ТОВАР":
        products = db.get_all_products()
        if not products:
            await update.message.reply_text("<b>Товаров нет!</b>", parse_mode="HTML")
            await admin_menu(update, context)
            return
        msg = "<b>ТОВАРЫ:</b>\n"
        for p in products:
            msg += f"ID {p[0]}: {p[1]} ({p[4]} USDT)\n"
        await update.message.reply_text(msg, parse_mode="HTML")
        await update.message.reply_text("Введите ID:", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True))
        context.user_data['admin_state'] = "del_id"
    elif text == "📋 ПЛАТЕЖИ":
        orders = db.get_pending_orders()
        if not orders:
            await update.message.reply_text("<b>Нет платежей!</b>", parse_mode="HTML")
            await admin_menu(update, context)
            return
        msg = "<b>ПЛАТЕЖИ НА ПРОВЕРКЕ:</b>\n\n"
        for o in orders:
            msg += f"Заказ <code>#{o[0]}</code>: {o[2]} USDT\n"
            msg += f"TX: <code>{o[3]}</code>\n"
            msg += f"/approve_{o[0]} или /reject_{o[0]}\n\n"
        await update.message.reply_text(msg, parse_mode="HTML")
    elif text == "📊 СТАТИСТИКА":
        products = db.get_all_products()
        orders = db.get_pending_orders()
        msg = f"<b>СТАТИСТИКА:</b>\n"
        msg += f"📦 Товаров: {len(products)}\n"
        msg += f"⏳ Платежей: {len(orders)}\n"
        msg += f"💰 Сумма: {sum(o[2] for o in orders)} USDT"
        await update.message.reply_text(msg, parse_mode="HTML")
        await admin_menu(update, context)
    
    elif admin_state == "add_name":
        if text == "❌ ОТМЕНА":
            await admin_menu(update, context)
            return
        context.user_data['temp_product'] = {'name': text}
        keyboard = [[KeyboardButton("🌿 НАТУР")], [KeyboardButton("⚗️ СИНТЕТИКА")], [KeyboardButton("🍄 ПСИХОДЕЛИКИ")]]
        await update.message.reply_text("Категория:", reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True))
        context.user_data['admin_state'] = "add_cat"
    
    elif admin_state == "add_cat":
        cat_map = {"🌿 НАТУР": "натур", "⚗️ СИНТЕТИКА": "синтетика", "🍄 ПСИХОДЕЛИКИ": "психоделики"}
        if text not in cat_map:
            return
        context.user_data['temp_product']['category'] = cat_map[text]
        await update.message.reply_text("Описание:", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True))
        context.user_data['admin_state'] = "add_desc"
    
    elif admin_state == "add_desc":
        if text == "❌ ОТМЕНА":
            await admin_menu(update, context)
            return
        context.user_data['temp_product']['description'] = text
        await update.message.reply_text("Цена USDT:", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True))
        context.user_data['admin_state'] = "add_price"
    
    elif admin_state == "add_price":
        if text == "❌ ОТМЕНА":
            await admin_menu(update, context)
            return
        try:
            context.user_data['temp_product']['price'] = float(text)
        except:
            await update.message.reply_text("❌ Введите число!")
            return
        await update.message.reply_text("Местонахождение:", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True))
        context.user_data['admin_state'] = "add_loc"
    
    elif admin_state == "add_loc":
        if text == "❌ ОТМЕНА":
            await admin_menu(update, context)
            return
        context.user_data['temp_product']['location'] = text
        await update.message.reply_text("Фото (или ПРОПУСТИТЬ):", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("⏭️ ПРОПУСТИТЬ")]], resize_keyboard=True))
        context.user_data['admin_state'] = "add_photo"
    
    elif admin_state == "add_photo":
        product = context.user_data['temp_product']
        product['image_url'] = None
        if update.message.photo:
            product['image_url'] = update.message.photo[-1].file_id
        
        pid = db.add_product(product['name'], product['category'], product['description'],
                            product['price'], product['location'], product.get('image_url'))
        await update.message.reply_text(f"✅ <b>Товар #{pid} добавлен!</b>", parse_mode="HTML")
        await admin_menu(update, context)
    
    elif admin_state == "del_id":
        if text == "❌ ОТМЕНА":
            await admin_menu(update, context)
            return
        try:
            pid = int(text)
            if db.delete_product(pid):
                await update.message.reply_text(f"✅ <b>Товар #{pid} удален!</b>", parse_mode="HTML")
            else:
                await update.message.reply_text("❌ <b>Не найден!</b>", parse_mode="HTML")
        except:
            pass
        await admin_menu(update, context)

async def approve_order(update: Update, context: ContextTypes.DEFAULT_TYPE, order_id: int) -> None:
    if db.update_order_status(order_id, "confirmed"):
        await update.message.reply_text(f"✅ <b>Заказ #{order_id} одобрен!</b>", parse_mode="HTML")
    await admin_menu(update, context)

async def reject_order(update: Update, context: ContextTypes.DEFAULT_TYPE, order_id: int) -> None:
    if db.update_order_status(order_id, "rejected"):
        await update.message.reply_text(f"❌ <b>Заказ #{order_id} отклонен!</b>", parse_mode="HTML")
    await admin_menu(update, context)