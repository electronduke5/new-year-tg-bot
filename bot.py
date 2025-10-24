"""
Главный файл Telegram бота для голосования
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from config.config import BOT_TOKEN
from database.database import Database
from handlers import common, admin, user
from middlewares.auth import AuthMiddleware


# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Главная функция запуска бота"""
    logger.info("Запуск бота...")

    # Инициализация бота и диспетчера
    bot = Bot(token=BOT_TOKEN)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Инициализация базы данных
    db = Database('bot.db')
    await db.init_db()
    logger.info("База данных инициализирована")

    # Регистрация middleware
    dp.message.middleware(AuthMiddleware(db))
    dp.callback_query.middleware(AuthMiddleware(db))
    logger.info("Middleware зарегистрированы")

    # Регистрация роутеров
    # Важно: порядок имеет значение!
    # common должен быть первым, чтобы обработать /start и /help
    dp.include_router(common.router)
    dp.include_router(admin.router)
    dp.include_router(user.router)
    logger.info("Роутеры зарегистрированы")

    try:
        # Запуск бота
        # db передаётся через middleware в data['db']
        logger.info("Бот запущен и готов к работе")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {e}")
