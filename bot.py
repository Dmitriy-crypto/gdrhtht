import logging
import asyncio
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.error import Conflict, RetryAfter
from config import BOT_TOKEN, GROUP_ID
from handlers.admin import admin_panel, admin_callback, admin_text_handler, is_admin
from handlers.user import start, user_callback
from handlers.order import handle_screenshot, order_callback, handle_manual_key

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    error = context.error
    if isinstance(error, Conflict):
        logger.error("Конфликт: другой экземпляр бота уже запущен или установлен webhook. Остановите другие экземпляры или удалите webhook.")
    else:
        logger.error(f"Exception while handling an update: {error}")

async def post_init_polling(application: Application) -> None:
    bot = application.bot
    while True:
        try:
            webhook_info = await bot.get_webhook_info()
            if webhook_info.url:
                logger.info(f"Обнаружен webhook: {webhook_info.url}. Удаляю...")
                await bot.delete_webhook(drop_pending_updates=True)
                await asyncio.sleep(2)
            break
        except RetryAfter as e:
            seconds = int(getattr(e, "retry_after", 1))
            logger.warning(f"Flood control exceeded. Retry in {seconds} seconds")
            await asyncio.sleep(seconds)
        except Exception as e:
            logger.warning(f"Ошибка при проверке webhook: {e}")
            break

def build_application(polling: bool = False):
    builder = Application.builder().token(BOT_TOKEN)
    if polling:
        builder = builder.post_init(post_init_polling)
    application = builder.build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("ap", admin_panel))
    application.add_handler(CallbackQueryHandler(admin_callback, pattern="^admin_"))
    application.add_handler(CallbackQueryHandler(order_callback, pattern="^order_"))
    application.add_handler(CallbackQueryHandler(user_callback))
    application.add_handler(MessageHandler(filters.PHOTO & ~filters.COMMAND, handle_screenshot))
    application.add_handler(MessageHandler(
        filters.Chat(GROUP_ID) & filters.TEXT & ~filters.COMMAND,
        handle_manual_key
    ))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, admin_text_handler))
    application.add_error_handler(error_handler)
    return application

def main():
    if not BOT_TOKEN:
        print("Ошибка: BOT_TOKEN не установлен. Создайте файл .env и укажите BOT_TOKEN")
        return

    webhook_base = (
        os.environ.get('RENDER_EXTERNAL_URL')
        or os.environ.get('REPLIT_APP_URL')
        or os.environ.get('PUBLIC_APP_URL')
        or os.environ.get('WEBHOOK_URL')
    )
    port = int(os.environ.get('PORT', 8080))

    if webhook_base:
        application = build_application(polling=False)
        webhook_url = f"{webhook_base.rstrip('/')}/webhook"
        logger.info("Режим webhook. URL: %s", webhook_url)
        application.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path="webhook",
            webhook_url=webhook_url
        )
    else:
        application = build_application(polling=True)
        logger.info("Режим polling. Запуск бота...")
        try:
            application.run_polling(
                allowed_updates=Update.ALL_TYPES,
                drop_pending_updates=True
            )
        except Conflict:
            logger.error("Конфликт при запуске. Остановите другие экземпляры или удалите webhook.")
        except KeyboardInterrupt:
            logger.info("Бот остановлен пользователем")
        except Exception as e:
            logger.error(f"Критическая ошибка: {e}")

if __name__ == '__main__':
    main()
