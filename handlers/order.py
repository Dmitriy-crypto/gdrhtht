import uuid
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from database import create_order, get_order, update_order, get_products, get_order_by_topic
from config import GROUP_ID
from key_manager import get_key

def create_order_for_user(user_id: int, product_id: str) -> str:
    order_id = str(uuid.uuid4())
    create_order(order_id, user_id, product_id, 'pending')
    return order_id

async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from handlers.admin import is_admin, admin_photo_handler
    if is_admin(update.effective_user.id) and context.user_data.get('admin_state') in ('waiting_post_text', 'waiting_post_photo', 'waiting_product_photo'):
        await admin_photo_handler(update, context)
        return
    order_id = context.user_data.get('waiting_screenshot')
    if not order_id:
        return
    
    order = get_order(order_id)
    if not order or order['status'] != 'pending':
        await update.message.reply_text("Заказ не найден или уже обработан.")
        context.user_data.pop('waiting_screenshot', None)
        return
    
    products = get_products()
    if order['product_id'] not in products:
        await update.message.reply_text("Товар не найден.")
        context.user_data.pop('waiting_screenshot', None)
        return
    
    product = products[order['product_id']]
    
    try:
        if update.message.photo:
            photo = update.message.photo[-1]
            file = await context.bot.get_file(photo.file_id)
            
            topic = await context.bot.create_forum_topic(
                chat_id=GROUP_ID,
                name=f"Заказ #{order_id[:8]} - {product['name']}"
            )
            
            update_order(order_id, topic_id=topic.message_thread_id, status='waiting_review')
            
            order_text = f"🆔 Заказ: {order_id}\n"
            order_text += f"👤 Пользователь: @{update.effective_user.username or 'без username'}\n"
            order_text += f"🆔 ID пользователя: {order['user_id']}\n"
            order_text += f"📦 Товар: {product['name']}\n"
            order_text += f"💰 Цена: {product['price']}₽\n\n"
            order_text += "Проверьте оплату и нажмите соответствующую кнопку."
            
            keyboard = [
                [
                    InlineKeyboardButton("✅ Выдать", callback_data=f"order_approve_{order_id}"),
                    InlineKeyboardButton("❌ Не выдавать", callback_data=f"order_reject_{order_id}")
                ]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await context.bot.send_photo(
                chat_id=GROUP_ID,
                message_thread_id=topic.message_thread_id,
                photo=file.file_id,
                caption=order_text,
                reply_markup=reply_markup
            )
            
            await update.message.reply_text("✅ Скриншот отправлен на проверку. Ожидайте подтверждения оплаты.")
            context.user_data.pop('waiting_screenshot', None)
        else:
            await update.message.reply_text("Пожалуйста, отправьте скриншот (фото).")
    except Exception as e:
        await update.message.reply_text(f"Ошибка при обработке заказа: {str(e)}")
        context.user_data.pop('waiting_screenshot', None)

async def order_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data.startswith("order_approve_"):
        order_id = data.replace("order_approve_", "")
        order = get_order(order_id)
        
        if not order:
            await query.edit_message_text("Заказ не найден.")
            return
        
        if order['status'] != 'waiting_review':
            await query.answer("Заказ уже обработан.", show_alert=True)
            return
        
        products = get_products()
        if order['product_id'] not in products:
            await query.edit_message_text("Товар не найден.")
            return
        
        product = products[order['product_id']]
        key = get_key(product['keys_file'])
        
        if not key:
            update_order(order_id, status='waiting_manual_key')
            current_text = query.message.text or query.message.caption or ""
            new_text = current_text + "\n\n⚠️ Автоматических товаров нет. Отправьте товар в эту тему сообщением, бот перешлёт его покупателю."
            
            if query.message.photo:
                await query.edit_message_caption(caption=new_text, reply_markup=None)
            else:
                await query.edit_message_text(text=new_text, reply_markup=None)
            return
        
        update_order(order_id, status='completed', key=key)
        
        current_text = query.message.text or query.message.caption or ""
        new_text = current_text + "\n\n✅ Заказ выдан."
        
        if query.message.photo:
            await query.edit_message_caption(caption=new_text, reply_markup=None)
        else:
            await query.edit_message_text(text=new_text, reply_markup=None)
        
        try:
            await context.bot.send_message(
                chat_id=order['user_id'],
                text=f"✅ Оплата подтверждена!\n\n"
                     f"📦 Товар: {product['name']}\n"
                     f"🔑 Ваш товар:\n`{key}`",
                parse_mode='Markdown'
            )
        except Exception as e:
            pass
    
    elif data.startswith("order_reject_"):
        order_id = data.replace("order_reject_", "")
        order = get_order(order_id)
        
        if not order:
            await query.edit_message_text("Заказ не найден.")
            return
        
        if order['status'] != 'waiting_review':
            await query.answer("Заказ уже обработан.", show_alert=True)
            return
        
        update_order(order_id, status='rejected')
        
        current_text = query.message.text or query.message.caption or ""
        new_text = current_text + "\n\n❌ Заказ отклонен."
        
        if query.message.photo:
            await query.edit_message_caption(caption=new_text, reply_markup=None)
        else:
            await query.edit_message_text(text=new_text, reply_markup=None)
        
        try:
            await context.bot.send_message(
                chat_id=order['user_id'],
                text="❌ Оплата не подтверждена. Если вы произвели оплату, свяжитесь с поддержкой."
            )
        except:
            pass

async def handle_manual_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != GROUP_ID:
        return
    if not update.message or not update.message.text:
        return
    topic_id = update.message.message_thread_id
    if topic_id is None:
        return

    order = get_order_by_topic(topic_id)
    if not order or order.get("status") != "waiting_manual_key":
        return

    products = get_products()
    product = products.get(order["product_id"])
    if not product:
        return

    key = update.message.text.strip()
    if not key:
        return

    update_order(order["_id"], status="completed", key=key)

    try:
        await context.bot.send_message(
            chat_id=order["user_id"],
            text=(
                "✅ Оплата подтверждена!\n\n"
                f"📦 Товар: {product['name']}\n"
                f"🔑 Ваш товар:\n`{key}`"
            ),
            parse_mode="Markdown"
        )
    except Exception:
        pass

    await update.message.reply_text("✅ Товар отправлен пользователю.")
