from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ContextTypes
from datetime import datetime
import database as db

async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [
        [KeyboardButton("🌿 НАТУР"), KeyboardButton("⚗️ СИНТЕТИКА"), KeyboardButton("🍄 ПСИХОДЕЛИКИ")],
        [KeyboardButton("🛒 КОРЗИНА"), KeyboardButton("📋 ЗАКАЗЫ")],
        [KeyboardButton("❓ СПРАВКА")]
    ]
    await update.message.reply_text(
        "🏪 <b>FAST CLUB</b>\n\n👇 Выберите категорию:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
        parse_mode="HTML"
    )
    context.user_data['state'] = "main_menu"

async def show_category(update: Update, context: ContextTypes.DEFAULT_TYPE, category: str) -> None:
    cat_map = {"🌿 НАТУР": "натур", "⚗️ СИНТЕТИКА": "синтетика", "🍄 ПСИХОДЕЛИКИ": "психоделики"}
    products = db.get_products_by_category(cat_map[category])
    
    if not products:
        await update.message.reply_text("😔 <b>Товаров нет!</b>", parse_mode="HTML")
        await show_main_menu(update, context)
        return
    
    context.user_data['current_products'] = products
    context.user_data['product_index'] = 0
    context.user_data['current_category'] = category
    await show_product_card(update, context, 0)

async def show_product_card(update: Update, context: ContextTypes.DEFAULT_TYPE, idx: int) -> None:
    products = context.user_data.get('current_products', [])
    
    if idx < 0 or idx >= len(products):
        await update.message.reply_text("❌ <b>Товар не найден!</b>", parse_mode="HTML")
        await show_main_menu(update, context)
        return
    
    product = products[idx]
    pid, name, desc, price, loc, img, created = product
    date = datetime.fromisoformat(created).strftime("%d.%m.%Y")
    
    info = f"""
📦 <b>{name}</b>

<i>{desc}</i>

💰 <b>Цена: {price} USDT</b>
📍 Местонахождение: <code>{loc}</code>
📅 Дата: {date}

🆔 ID товара: <code>#{pid}</code>
📊 Товар {idx + 1} из {len(products)}
    """
    
    if img:
        try:
            await update.message.reply_photo(photo=img, caption=info, parse_mode="HTML")
        except:
            await update.message.reply_text(info, parse_mode="HTML")
    else:
        await update.message.reply_text(info, parse_mode="HTML")
    
    keyboard = []
    nav = []
    if idx > 0:
        nav.append(KeyboardButton("⬅️"))
    if idx < len(products) - 1:
        nav.append(KeyboardButton("➡️"))
    if nav:
        keyboard.append(nav)
    
    keyboard.append([KeyboardButton(f"➕ В КОРЗИНУ (ID: {pid})")])
    keyboard.append([KeyboardButton("📂 КАТЕГОРИИ"), KeyboardButton("🛒 КОРЗИНА")])
    
    await update.message.reply_text("Действие:", reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True))
    context.user_data['product_index'] = idx
    context.user_data['state'] = "viewing_product"

async def add_to_cart(update: Update, context: ContextTypes.DEFAULT_TYPE, pid: int) -> None:
    product = db.get_product_by_id(pid)
    if not product:
        await update.message.reply_text("❌ <b>Товар не найден!</b>", parse_mode="HTML")
        return
    
    cart = context.user_data.get('cart', [])
    for item in cart:
        if item['product_id'] == pid:
            item['quantity'] += 1
            await update.message.reply_text(
                f"✅ <b>{product[1]}</b>\n\nКол-во в корзине: {item['quantity']} шт.",
                parse_mode="HTML"
            )
            return
    
    cart.append({'product_id': pid, 'quantity': 1})
    context.user_data['cart'] = cart
    await update.message.reply_text(
        f"✅ <b>{product[1]}</b> добавлен в корзину!",
        parse_mode="HTML"
    )
    await show_main_menu(update, context)

async def show_cart(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cart = context.user_data.get('cart', [])
    
    if not cart:
        await update.message.reply_text("🛒 <b>Корзина пуста!</b>", parse_mode="HTML")
        await show_main_menu(update, context)
        return
    
    text = "🛒 <b>КОРЗИНА</b>\n\n"
    total = 0
    for idx, item in enumerate(cart, 1):
        product = db.get_product_by_id(item['product_id'])
        if product:
            price = product[3] * item['quantity']
            total += price
            text += f"{idx}. <b>{product[1]}</b>\n"
            text += f"   ✖️ {item['quantity']} × {product[3]} USDT = <b>{price} USDT</b>\n\n"
    
    text += "━━━━━━━━━━━━━━━━━━━━━\n"
    text += f"💰 <b>ИТОГО: {total} USDT</b>"
    
    keyboard = [
        [KeyboardButton("✅ ОФОРМИТЬ ЗАКАЗ")],
        [KeyboardButton("🗑️ ОЧИСТИТЬ"), KeyboardButton("➕ ДОБАВИТЬ ЕЩЕ")],
        [KeyboardButton("📂 КАТЕГОРИИ")]
    ]
    
    await update.message.reply_text(text, reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True), parse_mode="HTML")
    context.user_data['state'] = "in_cart"

async def checkout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    cart = context.user_data.get('cart', [])
    if not cart:
        await update.message.reply_text("🛒 <b>Корзина пуста!</b>", parse_mode="HTML")
        return
    
    user_id = context.user_data.get('user_id')
    items = [(item['product_id'], item['quantity']) for item in cart]
    order_id = db.create_order(user_id, items)
    order = db.get_order(order_id)
    total = order[2]
    
    info = f"""
💳 <b>ОФОРМЛЕНИЕ ЗАКАЗА</b>

📋 Заказ: <code>#{order_id}</code>
💰 Сумма: <b>{total} USDT</b>

🔗 <b>АДРЕС ДЛЯ ОПЛАТЫ:</b>
<code>TG8ZccdcxidCmjJ3WtxDQFRetSV35gTfZ2</code>

⚠️ <b>ОБЯЗАТЕЛЬНО:</b>
✓ Используйте сеть TRC20
✓ Отправьте ровно {total} USDT
✓ Скопируйте хеш транзакции
    """
    
    context.user_data['pending_order_id'] = order_id
    context.user_data['cart'] = []
    
    keyboard = [
        [KeyboardButton("✅ ПЛАТЕЖ ОТПРАВЛЕН")],
        [KeyboardButton("❌ ОТМЕНА")]
    ]
    await update.message.reply_text(info, reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True), parse_mode="HTML")
    context.user_data['state'] = "payment"

async def receive_tx_hash(update: Update, context: ContextTypes.DEFAULT_TYPE, tx_hash: str) -> None:
    order_id = context.user_data.get('pending_order_id')
    if not order_id:
        await show_main_menu(update, context)
        return
    
    db.update_order_status(order_id, "pending_admin", tx_hash)
    
    confirm_msg = f"""
✅ <b>ПЛАТЕЖ ПОЛУЧЕН!</b>

📋 Номер заказа: <code>#{order_id}</code>
🔐 TX Hash: <code>{tx_hash}</code>

👨‍💼 Администратор проверит платеж
⏳ Обычно это занимает 15-30 минут

🔔 Вы получите уведомление после подтверждения
    """
    
    await update.message.reply_text(confirm_msg, parse_mode="HTML")
    
    admin_id = context.bot_data.get('admin_id')
    if admin_id and context.bot:
        order = db.get_order(order_id)
        order_items = db.get_order_items(order_id)
        
        admin_msg = f"""
🔔 <b>НОВЫЙ ПЛАТЕЖ!</b>

📋 Заказ: <code>#{order_id}</code>
👤 От: <code>{update.effective_user.id}</code>
💰 Сумма: <b>{order[2]} USDT</b>
🔐 TX: <code>{tx_hash}</code>

📦 Товары:
"""
        for item in order_items:
            admin_msg += f"• {item[1]} x{item[2]}\n"
        
        admin_msg += f"\n/approve_{order_id}\n/reject_{order_id}"
        
        try:
            await context.bot.send_message(chat_id=admin_id, text=admin_msg, parse_mode="HTML")
        except:
            pass
    
    await show_main_menu(update, context)

async def show_my_orders(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = context.user_data.get('user_id')
    orders = db.get_user_orders(user_id)
    
    if not orders:
        await update.message.reply_text("📭 <b>У вас пока нет заказов!</b>", parse_mode="HTML")
        await show_main_menu(update, context)
        return
    
    emoji = {"pending_payment": "⏳", "pending_admin": "👨‍💼", "confirmed": "✅", "delivered": "📦", "rejected": "❌"}
    
    text = "📋 <b>МОИ ЗАКАЗЫ</b>\n\n"
    for oid, total, status, _ in orders:
        e = emoji.get(status, "❓")
        text += f"{e} Заказ <code>#{oid}</code>\n"
        text += f"   💰 {total} USDT | {status}\n\n"
    
    keyboard = [[KeyboardButton("📂 КАТЕГОРИИ")]]
    await update.message.reply_text(text, reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True), parse_mode="HTML")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    help_text = """
❓ <b>СПРАВКА</b>

<b>Fast Club</b> - магазин премиум товаров

📌 <b>КАК ИСПОЛЬЗОВАТЬ:</b>
1️⃣ Выберите категорию товара
2️⃣ Посмотрите описание и цену
3️⃣ Добавьте в корзину
4️⃣ Оформите заказ
5️⃣ Отправьте платеж USDT
6️⃣ Получите уведомление об одобрении

💳 <b>СПОСОБ ОПЛАТЫ:</b>
Монета: USDT (TRC20)
Адрес: TG8ZccdcxidCmjJ3WtxDQFRetSV35gTfZ2

⚠️ <b>ВАЖНО:</b>
• Используйте только TRC20 сеть
• Отправляйте ровно указанную сумму
• Сохраняйте хеш транзакции

📞 <b>КОНТАКТ:</b>
По вопросам пишите администратору

🏪 Fast Club - надёжный партнёр!
    """
    await update.message.reply_text(help_text, parse_mode="HTML")
    await show_main_menu(update, context)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    context.user_data['user_id'] = user_id
    context.user_data['logged_in'] = False
    context.user_data['cart'] = []
    context.user_data['state'] = "auth_menu"
    
    welcome = f"""
  🏪 <b>FAST CLUB</b> 🏪             
     Premium Shop Bot


👋 Привет, <b>{user_name}</b>!

Добро пожаловать в <b>Fast Club</b> - лучший магазин качественных товаров!

🌿 НАТУР - натуральные продукты
⚗️ СИНТЕТИКА - синтетические вещества
🍄 ПСИХОДЕЛИКИ - психоактивные грибы

💯 Гарантированное качество
🚀 Быстрая доставка
🔒 Безопасная оплата USDT

🔐 Нужна регистрация для начала!
    """
    
    await update.message.reply_text(welcome, parse_mode="HTML")
    
    keyboard = [[KeyboardButton("📝 РЕГИСТРАЦИЯ")], [KeyboardButton("🔓 ВХОД")]]
    await update.message.reply_text(
        "👇 Выберите действие:",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    
    text = update.message.text
    state = context.user_data.get('state')
    user_id = context.user_data.get('user_id')
    logged_in = context.user_data.get('logged_in', False)
    
    if not logged_in:
        if state == "auth_menu":
            if text == "📝 РЕГИСТРАЦИЯ":
                await update.message.reply_text(
                    "📝 Введите <b>ЛОГИН</b> (минимум 3 символа):",
                    reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True),
                    parse_mode="HTML"
                )
                context.user_data['state'] = "reg_username"
            elif text == "🔓 ВХОД":
                await update.message.reply_text(
                    "📝 Введите <b>ЛОГИН</b>:",
                    reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True),
                    parse_mode="HTML"
                )
                context.user_data['state'] = "login_username"
        
        elif state == "reg_username":
            if text == "❌ ОТМЕНА":
                await start(update, context)
            elif len(text) < 3:
                await update.message.reply_text("❌ Минимум 3 символа!")
            elif db.user_exists(text):
                await update.message.reply_text("❌ Этот логин уже занят!")
            else:
                context.user_data['temp_username'] = text
                await update.message.reply_text(
                    "🔐 Введите <b>ПАРОЛЬ</b> (минимум 4 символа):",
                    reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True),
                    parse_mode="HTML"
                )
                context.user_data['state'] = "reg_password"
        
        elif state == "reg_password":
            if text == "❌ ОТМЕНА":
                await start(update, context)
            elif len(text) < 4:
                await update.message.reply_text("❌ Минимум 4 символа!")
            else:
                username = context.user_data.get('temp_username')
                if db.register_user(user_id, username, text):
                    context.user_data['logged_in'] = True
                    context.user_data['username'] = username
                    await update.message.reply_text(
                        f"✅ <b>Аккаунт создан!</b>\n\nДобро пожаловать, <b>{username}</b>! 🎉",
                        parse_mode="HTML"
                    )
                    await show_main_menu(update, context)
        
        elif state == "login_username":
            if text == "❌ ОТМЕНА":
                await start(update, context)
            else:
                context.user_data['temp_username'] = text
                await update.message.reply_text(
                    "🔐 Введите <b>ПАРОЛЬ</b>:",
                    reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True),
                    parse_mode="HTML"
                )
                context.user_data['state'] = "login_password"
        
        elif state == "login_password":
            if text == "❌ ОТМЕНА":
                await start(update, context)
            else:
                username = context.user_data.get('temp_username')
                if db.login_user(username, text):
                    context.user_data['logged_in'] = True
                    context.user_data['username'] = username
                    await update.message.reply_text(
                        f"✅ <b>Вы вошли!</b>\n\nДобро пожаловать, <b>{username}</b>! 👋",
                        parse_mode="HTML"
                    )
                    await show_main_menu(update, context)
                else:
                    await update.message.reply_text("❌ <b>Неверный логин или пароль!</b>", parse_mode="HTML")
        return
    
    if text in ["⬅️ НАЗАД", "📂 КАТЕГОРИИ"]:
        await show_main_menu(update, context)
    elif text in ["🌿 НАТУР", "⚗️ СИНТЕТИКА", "🍄 ПСИХОДЕЛИКИ"]:
        await show_category(update, context, text)
    elif text == "🛒 КОРЗИНА":
        await show_cart(update, context)
    elif text == "📋 ЗАКАЗЫ":
        await show_my_orders(update, context)
    elif text == "❓ СПРАВКА":
        await help_command(update, context)
    elif text == "✅ ОФОРМИТЬ ЗАКАЗ":
        await checkout(update, context)
    elif text == "✅ ПЛАТЕЖ ОТПРАВЛЕН":
        await update.message.reply_text(
            "📝 <b>Введите ХЕШ ТРАНЗАКЦИИ:</b>\n\n<code>(скопируйте из истории кошелька)</code>",
            reply_markup=ReplyKeyboardMarkup([[KeyboardButton("❌ ОТМЕНА")]], resize_keyboard=True),
            parse_mode="HTML"
        )
        context.user_data['state'] = "tx_hash"
    elif text == "🗑️ ОЧИСТИТЬ":
        context.user_data['cart'] = []
        await update.message.reply_text("🗑️ <b>Корзина очищена!</b>", parse_mode="HTML")
        await show_main_menu(update, context)
    elif text == "➕ ДОБАВИТЬ ЕЩЕ":
        await show_main_menu(update, context)
    elif text == "⬅️":
        await show_product_card(update, context, context.user_data.get('product_index', 0) - 1)
    elif text == "➡️":
        await show_product_card(update, context, context.user_data.get('product_index', 0) + 1)
    elif text.startswith("➕ В КОРЗИНУ"):
        try:
            pid = int(text.split("#")[1].rstrip(")"))
            await add_to_cart(update, context, pid)
        except:
            pass
    elif state == "tx_hash":
        if text == "❌ ОТМЕНА":
            await show_main_menu(update, context)
        else:
            await receive_tx_hash(update, context, text)
    elif state == "payment":
        if text == "❌ ОТМЕНА":
            await show_main_menu(update, context)