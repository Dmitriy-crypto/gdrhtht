from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import get_categories, get_products
from key_manager import count_keys
from config import OZON_CARD, OZON_PHONE, VTB_CARD, VTB_PHONE, CRYPTO_LINK
from handlers.order import create_order_for_user

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    categories = get_categories()
    if not categories:
        await update.message.reply_text("Товары временно недоступны.")
        return
    
    keyboard = []
    for cat_id, cat_data in categories.items():
        keyboard.append([InlineKeyboardButton(
            cat_data['name'],
            callback_data=f"category_{cat_id}"
        )])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Выберите категорию:", reply_markup=reply_markup)

async def user_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data.startswith("category_"):
        category_id = data.replace("category_", "")
        categories = get_categories()
        products = get_products()
        
        if category_id not in categories:
            await query.edit_message_text("Категория не найдена.")
            return
        
        category = categories[category_id]
        keyboard = []
        
        for prod_id in category['products']:
            if prod_id in products:
                prod = products[prod_id]
                keyboard.append([InlineKeyboardButton(
                    f"{prod['name']} - {prod['price']}₽",
                    callback_data=f"product_{prod_id}"
                )])
        
        if not keyboard:
            keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="back_to_categories")])
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text("В этой категории пока нет товаров.")
            return
        
        keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="back_to_categories")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"Товары в категории '{category['name']}':", reply_markup=reply_markup)
    
    elif data == "back_to_categories":
        categories = get_categories()
        keyboard = []
        for cat_id, cat_data in categories.items():
            keyboard.append([InlineKeyboardButton(
                cat_data['name'],
                callback_data=f"category_{cat_id}"
            )])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Выберите категорию:", reply_markup=reply_markup)
    
    elif data.startswith("product_"):
        product_id = data.replace("product_", "")
        products = get_products()
        
        if product_id not in products:
            await query.edit_message_text("Товар не найден.")
            return
        
        product = products[product_id]
        context.user_data['selected_product'] = product_id
        keyboard = [
            [InlineKeyboardButton("💳 Ozon банк", callback_data=f"payment_ozon_{product_id}")],
            [InlineKeyboardButton("💳 ВТБ банк", callback_data=f"payment_vtb_{product_id}")],
            [InlineKeyboardButton("💱 Crypto", callback_data=f"payment_crypto_{product_id}")],
            [InlineKeyboardButton("◀️ Назад", callback_data=f"category_{product['category_id']}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        caption = f"📦 {product['name']}\n💰 Цена: {product['price']}₽\n\nВыберите способ оплаты:"
        photo_id = product.get('photo_file_id')
        if photo_id:
            await query.message.delete()
            await context.bot.send_photo(
                chat_id=query.message.chat_id,
                photo=photo_id,
                caption=caption,
                reply_markup=reply_markup
            )
        else:
            await query.edit_message_text(caption, reply_markup=reply_markup)
    
    elif data.startswith("payment_ozon_"):
        product_id = data.replace("payment_ozon_", "")
        products = get_products()
        
        if product_id not in products:
            await query.edit_message_text("Товар не найден.")
            return
        
        product = products[product_id]
        order_id = create_order_for_user(query.from_user.id, product_id)
        context.user_data['current_order'] = order_id
        
        keyboard = [
            [InlineKeyboardButton("✅ Я оплатил", callback_data=f"paid_{order_id}")],
            [InlineKeyboardButton("◀️ Отмена", callback_data=f"product_{product_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = f"📦 Товар: {product['name']}\n"
        text += f"💰 Цена: {product['price']}₽\n"
        text += "💳 Способ оплаты: Ozon банк\n"
        text += f"💳 Карта: {OZON_CARD}\n"
        text += f"📱 Телефон: {OZON_PHONE}\n\n"
        text += "После оплаты нажмите кнопку 'Я оплатил' и отправьте скриншот оплаты."
        photo_id = product.get('photo_file_id')
        if photo_id:
            await query.message.delete()
            await context.bot.send_photo(chat_id=query.message.chat_id, photo=photo_id, caption=text, reply_markup=reply_markup)
        else:
            await query.edit_message_text(text, reply_markup=reply_markup)
    
    elif data.startswith("payment_vtb_"):
        product_id = data.replace("payment_vtb_", "")
        products = get_products()
        
        if product_id not in products:
            await query.edit_message_text("Товар не найден.")
            return
        
        product = products[product_id]
        order_id = create_order_for_user(query.from_user.id, product_id)
        context.user_data['current_order'] = order_id
        
        keyboard = [
            [InlineKeyboardButton("✅ Я оплатил", callback_data=f"paid_{order_id}")],
            [InlineKeyboardButton("◀️ Отмена", callback_data=f"product_{product_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = f"📦 Товар: {product['name']}\n"
        text += f"💰 Цена: {product['price']}₽\n"
        text += "💳 Способ оплаты: ВТБ банк\n"
        text += f"💳 Карта: {VTB_CARD}\n"
        text += f"📱 Телефон: {VTB_PHONE}\n\n"
        text += "После оплаты нажмите кнопку 'Я оплатил' и отправьте скриншот оплаты."
        photo_id = product.get('photo_file_id')
        if photo_id:
            await query.message.delete()
            await context.bot.send_photo(chat_id=query.message.chat_id, photo=photo_id, caption=text, reply_markup=reply_markup)
        else:
            await query.edit_message_text(text, reply_markup=reply_markup)
    
    elif data.startswith("payment_crypto_"):
        product_id = data.replace("payment_crypto_", "")
        products = get_products()
        
        if product_id not in products:
            await query.edit_message_text("Товар не найден.")
            return
        
        product = products[product_id]
        order_id = create_order_for_user(query.from_user.id, product_id)
        context.user_data['current_order'] = order_id
        
        keyboard = [
            [InlineKeyboardButton("✅ Я оплатил", callback_data=f"paid_{order_id}")],
            [InlineKeyboardButton("◀️ Отмена", callback_data=f"product_{product_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = f"📦 Товар: {product['name']}\n"
        text += f"💰 Цена: {product['price']}₽\n"
        text += "💱 Способ оплаты: Crypto\n"
        text += f"🔗 Ссылка для оплаты: {CRYPTO_LINK}\n\n"
        text += "После оплаты нажмите кнопку 'Я оплатил' и отправьте скриншот оплаты."
        photo_id = product.get('photo_file_id')
        if photo_id:
            await query.message.delete()
            await context.bot.send_photo(chat_id=query.message.chat_id, photo=photo_id, caption=text, reply_markup=reply_markup)
        else:
            await query.edit_message_text(text, reply_markup=reply_markup)
    
    elif data.startswith("paid_"):
        order_id = data.replace("paid_", "")
        context.user_data['waiting_screenshot'] = order_id
        await query.edit_message_text("Отправьте скриншот оплаты:")
