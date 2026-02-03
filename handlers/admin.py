import uuid
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import get_categories, add_category, get_products, add_product, save_products, save_categories
from key_manager import count_keys
from config import ADMIN_IDS, CHANNEL_ID, BOT_CHANNEL_LINK

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("У вас нет доступа к админ-панели.")
        return
    
    categories = get_categories()
    keyboard = [
        [InlineKeyboardButton("➕ Добавить категорию", callback_data="admin_add_category")],
        [InlineKeyboardButton("📦 Управление товарами", callback_data="admin_manage_products")],
        [InlineKeyboardButton("📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton("📢 Выложить пост в канал", callback_data="admin_post_channel")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("Админ-панель", reply_markup=reply_markup)

async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if not is_admin(query.from_user.id):
        await query.edit_message_text("У вас нет доступа к админ-панели.")
        return
    
    data = query.data
    
    if data == "admin_add_category":
        context.user_data['admin_state'] = 'waiting_category_name'
        await query.edit_message_text("Введите название категории:")
    
    elif data == "admin_manage_products":
        categories = get_categories()
        if not categories:
            await query.edit_message_text("Нет категорий. Сначала добавьте категорию.")
            return
        
        keyboard = []
        for cat_id, cat_data in categories.items():
            keyboard.append([InlineKeyboardButton(
                f"📁 {cat_data['name']}",
                callback_data=f"admin_category_{cat_id}"
            )])
        keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="admin_back")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Выберите категорию:", reply_markup=reply_markup)
    
    elif data == "admin_stats":
        categories = get_categories()
        products = get_products()
        stats_text = f"📊 Статистика:\n\n"
        stats_text += f"Категорий: {len(categories)}\n"
        stats_text += f"Товаров: {len(products)}\n\n"
        
        for prod_id, prod_data in products.items():
            keys_count = count_keys(prod_data['keys_file'])
            stats_text += f"{prod_data['name']}: {keys_count} товаров\n"
        
        keyboard = [[InlineKeyboardButton("◀️ Назад", callback_data="admin_back")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(stats_text, reply_markup=reply_markup)
    
    elif data.startswith("admin_category_"):
        category_id = data.replace("admin_category_", "")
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
                keys_count = count_keys(prod['keys_file'])
                keyboard.append([InlineKeyboardButton(
                    f"{prod['name']} ({prod['price']}₽) [{keys_count}]",
                    callback_data=f"admin_product_{prod_id}"
                )])
        
        keyboard.append([InlineKeyboardButton("➕ Добавить товар", callback_data=f"admin_add_product_{category_id}")])
        keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="admin_manage_products")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(f"Товары в категории '{category['name']}':", reply_markup=reply_markup)
    
    elif data.startswith("admin_add_product_"):
        category_id = data.replace("admin_add_product_", "")
        context.user_data['admin_state'] = 'waiting_product_name'
        context.user_data['admin_category_id'] = category_id
        await query.edit_message_text("Введите название товара:")
    
    elif data.startswith("admin_product_"):
        product_id = data.replace("admin_product_", "")
        products = get_products()
        if product_id not in products:
            await query.edit_message_text("Товар не найден.")
            return
        
        product = products[product_id]
        keys_count = count_keys(product['keys_file'])
        has_photo = bool(product.get('photo_file_id'))
        text = f"📦 {product['name']}\n"
        text += f"Цена: {product['price']}₽\n"
        text += f"Товаров: {keys_count}\n"
        text += f"Фото: {'да' if has_photo else 'нет'}\n"
        text += f"Файл товаров: {product['keys_file']}"
        
        keyboard = [
            [InlineKeyboardButton("✏️ Изменить цену", callback_data=f"admin_edit_price_{product_id}")],
            [InlineKeyboardButton("📷 Изменить фото", callback_data=f"admin_set_photo_{product_id}")],
            [InlineKeyboardButton("🔑 Добавить товары", callback_data=f"admin_add_keys_{product_id}")],
            [InlineKeyboardButton("◀️ Назад", callback_data=f"admin_category_{product['category_id']}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup)
    
    elif data.startswith("admin_set_photo_"):
        product_id = data.replace("admin_set_photo_", "")
        products = get_products()
        if product_id not in products:
            await query.edit_message_text("Товар не найден.")
            return
        context.user_data['admin_state'] = 'waiting_product_photo'
        context.user_data['admin_product_id'] = product_id
        context.user_data['admin_new_product'] = False
        await query.edit_message_text("Отправьте фото товара или напишите «пропустить».")
    
    elif data.startswith("admin_edit_price_"):
        product_id = data.replace("admin_edit_price_", "")
        context.user_data['admin_state'] = 'waiting_product_price'
        context.user_data['admin_product_id'] = product_id
        await query.edit_message_text("Введите новую цену:")
    
    elif data.startswith("admin_add_keys_"):
        product_id = data.replace("admin_add_keys_", "")
        products = get_products()
        if product_id not in products:
            await query.edit_message_text("Товар не найден.")
            return
        
        product = products[product_id]
        context.user_data['admin_state'] = 'waiting_keys'
        context.user_data['admin_product_id'] = product_id
        await query.edit_message_text(f"Отправьте товары для '{product['name']}' (по одному на строку):")
    
    elif data == "admin_post_channel":
        if not CHANNEL_ID:
            await query.edit_message_text("CHANNEL_ID не задан в .env. Укажите ID канала для публикации.")
            return
        context.user_data['admin_state'] = 'waiting_post_text'
        await query.edit_message_text("Введите текст поста. Затем можно отправить фото (или напишите «без фото»).")

    elif data == "admin_back":
        categories = get_categories()
        keyboard = [
            [InlineKeyboardButton("➕ Добавить категорию", callback_data="admin_add_category")],
            [InlineKeyboardButton("📦 Управление товарами", callback_data="admin_manage_products")],
            [InlineKeyboardButton("📊 Статистика", callback_data="admin_stats")],
            [InlineKeyboardButton("📢 Выложить пост в канал", callback_data="admin_post_channel")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text("Админ-панель", reply_markup=reply_markup)

async def admin_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    
    state = context.user_data.get('admin_state')
    
    if state == 'waiting_category_name':
        category_name = update.message.text.strip()
        if not category_name:
            await update.message.reply_text("Название категории не может быть пустым.")
            return
        
        category_id = str(uuid.uuid4())
        add_category(category_id, category_name)
        context.user_data['admin_state'] = None
        await update.message.reply_text(f"Категория '{category_name}' добавлена.")
    
    elif state == 'waiting_product_name':
        product_name = update.message.text.strip()
        if not product_name:
            await update.message.reply_text("Название товара не может быть пустым.")
            return
        
        context.user_data['admin_product_name'] = product_name
        context.user_data['admin_state'] = 'waiting_product_price'
        await update.message.reply_text("Введите цену товара:")
    
    elif state == 'waiting_product_price':
        try:
            price = float(update.message.text.strip().replace(',', '.'))
            if price <= 0:
                raise ValueError
            
            product_id = context.user_data.get('admin_product_id')
            category_id = context.user_data.get('admin_category_id')
            product_name = context.user_data.get('admin_product_name')
            
            if product_id and not category_id:
                from database import get_products, save_products
                products = get_products()
                if product_id in products:
                    products[product_id]['price'] = price
                    save_products(products)
                    context.user_data.clear()
                    await update.message.reply_text(f"Цена товара обновлена: {price}₽")
                else:
                    await update.message.reply_text("Товар не найден.")
                    context.user_data.clear()
            elif category_id and product_name:
                product_id = str(uuid.uuid4())
                keys_file = f"{product_id}.txt"
                add_product(product_id, category_id, product_name, price, keys_file)
                context.user_data['admin_state'] = 'waiting_product_photo'
                context.user_data['admin_product_id'] = product_id
                context.user_data['admin_new_product'] = True
                await update.message.reply_text("Отправьте фото товара или напишите «пропустить».")
            else:
                await update.message.reply_text("Ошибка. Начните заново.")
                context.user_data.clear()
        except ValueError:
            await update.message.reply_text("Неверный формат цены. Введите число.")
    
    elif state == 'waiting_product_photo':
        text_lower = update.message.text.strip().lower()
        if text_lower in ('пропустить', 'нет', 'нет фото'):
            is_new = context.user_data.pop('admin_new_product', False)
            context.user_data.pop('admin_state', None)
            context.user_data.pop('admin_product_id', None)
            if is_new:
                await update.message.reply_text(
                    f"Товар добавлен. Теперь добавьте товары:\n"
                    f"1. Нажмите '📦 Управление товарами'\n"
                    f"2. Выберите категорию\n"
                    f"3. Выберите товар\n"
                    f"4. Нажмите '🔑 Добавить товары'\n"
                    f"5. Отправьте товары (по одному на строку)"
                )
            else:
                await update.message.reply_text("Фото не изменено.")
        else:
            await update.message.reply_text("Отправьте фото или напишите «пропустить».")
    
    elif state == 'waiting_post_text':
        context.user_data['admin_post_text'] = update.message.text.strip()
        context.user_data['admin_state'] = 'waiting_post_photo'
        await update.message.reply_text("Отправьте фото для поста или напишите «без фото».")
    
    elif state == 'waiting_post_photo':
        text = update.message.text.strip().lower()
        if text in ('без фото', 'пропустить', 'нет', 'нет фото'):
            post_text = context.user_data.get('admin_post_text', '')
            if not post_text:
                await update.message.reply_text("Текст поста не задан. Начните заново: /ap → Выложить пост в канал.")
                context.user_data.pop('admin_state', None)
                context.user_data.pop('admin_post_text', None)
                return
            try:
                keyboard = [[InlineKeyboardButton("Перейти в бота", url=BOT_CHANNEL_LINK)]]
                await context.bot.send_message(
                    chat_id=CHANNEL_ID,
                    text=post_text,
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                context.user_data.pop('admin_state', None)
                context.user_data.pop('admin_post_text', None)
                await update.message.reply_text("✅ Пост опубликован в канал.")
            except Exception as e:
                await update.message.reply_text(f"Ошибка публикации: {e}")
        else:
            await update.message.reply_text("Отправьте фото или напишите «без фото».")
    
    elif state == 'waiting_keys':
        product_id = context.user_data.get('admin_product_id')
        if not product_id:
            await update.message.reply_text("Ошибка. Начните заново.")
            context.user_data.clear()
            return
        
        from key_manager import add_key
        from database import get_products
        
        products = get_products()
        if product_id not in products:
            await update.message.reply_text("Товар не найден.")
            context.user_data.clear()
            return
        
        keys_text = update.message.text.strip()
        keys = [k.strip() for k in keys_text.split('\n') if k.strip()]
        
        if not keys:
            await update.message.reply_text("Товары не найдены.")
            return
        
        keys_file = products[product_id]['keys_file']
        added_count = 0
        for key in keys:
            add_key(keys_file, key)
            added_count += 1
        
        context.user_data.clear()
        await update.message.reply_text(f"Добавлено товаров: {added_count}")


async def admin_photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return
    state = context.user_data.get('admin_state')
    if state == 'waiting_product_photo':
        product_id = context.user_data.get('admin_product_id')
        if not product_id:
            return
        products = get_products()
        if product_id not in products:
            context.user_data.pop('admin_state', None)
            context.user_data.pop('admin_product_id', None)
            context.user_data.pop('admin_new_product', None)
            return
        photo = update.message.photo[-1]
        products[product_id]['photo_file_id'] = photo.file_id
        save_products(products)
        is_new = context.user_data.pop('admin_new_product', False)
        context.user_data.pop('admin_state', None)
        context.user_data.pop('admin_product_id', None)
        if is_new:
            await update.message.reply_text(
                "Товар добавлен. Теперь добавьте товары:\n"
                "1. Нажмите '📦 Управление товарами'\n"
                "2. Выберите категорию\n"
                "3. Выберите товар\n"
                "4. Нажмите '🔑 Добавить товары'\n"
                "5. Отправьте товары (по одному на строку)"
            )
        else:
            await update.message.reply_text("Фото товара сохранено.")
        return
    if state not in ('waiting_post_text', 'waiting_post_photo'):
        return
    if not CHANNEL_ID:
        await update.message.reply_text("CHANNEL_ID не задан в .env.")
        context.user_data.pop('admin_state', None)
        context.user_data.pop('admin_post_text', None)
        return
    photo = update.message.photo[-1]
    caption = (update.message.caption or "").strip()
    if state == 'waiting_post_text':
        post_text = caption or None
    else:
        post_text = context.user_data.get('admin_post_text', '') or caption or None
    try:
        keyboard = [[InlineKeyboardButton("Перейти в бота", url=BOT_CHANNEL_LINK)]]
        await context.bot.send_photo(
            chat_id=CHANNEL_ID,
            photo=photo.file_id,
            caption=post_text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        context.user_data.pop('admin_state', None)
        context.user_data.pop('admin_post_text', None)
        await update.message.reply_text("✅ Пост опубликован в канал.")
    except Exception as e:
        await update.message.reply_text(f"Ошибка публикации: {e}")
