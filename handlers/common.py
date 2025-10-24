"""
Общие обработчики команд (/start, /help)
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext

from database.database import Database
from keyboards.admin_kb import get_admin_main_menu
from keyboards.user_kb import get_user_main_menu
from utils.helpers import format_user_info

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext, **kwargs):
    """Обработчик команды /start"""
    # Получаем параметры из kwargs (переданы через middleware)
    db: Database = kwargs.get('db')
    is_admin: bool = kwargs.get('is_admin', False)
    is_approved: bool = kwargs.get('is_approved', False)

    # Очищаем состояние при старте
    await state.clear()

    user = message.from_user

    # Проверяем, есть ли пользователь в базе
    user_data = await db.get_user_by_tg_id(user.id)

    if not user_data:
        # Создаем нового пользователя
        await db.create_user(
            tg_id=user.id,
            username=user.username,
            full_name=user.full_name
        )

    # Администратор
    if is_admin:
        pending_requests = await db.get_pending_requests()
        await message.answer(
            f"👋 Привет, Администратор!\n\n"
            f"Добро пожаловать в панель управления ботом для голосования.\n\n"
            f"📋 Ожидающих заявок: {len(pending_requests)}",
            reply_markup=get_admin_main_menu(len(pending_requests))
        )
        return

    # Одобренный пользователь
    if is_approved:
        await message.answer(
            f"👋 Привет, {user.first_name}!\n\n"
            f"Добро пожаловать в бот для голосования.\n\n"
            f"Выберите действие из меню ниже:",
            reply_markup=get_user_main_menu()
        )
        return

    # Новый пользователь или пользователь с ожидающей заявкой
    has_pending = await db.has_pending_request(user.id)

    if has_pending:
        await message.answer(
            "⏳ Ваша заявка на рассмотрении.\n\n"
            "Пожалуйста, дождитесь одобрения администратора.\n"
            "Мы уведомим вас, когда заявка будет обработана."
        )
    else:
        # Создаем новую заявку
        await db.create_access_request(
            tg_id=user.id,
            username=user.username,
            full_name=user.full_name
        )

        # Уведомляем пользователя
        await message.answer(
            "📝 Ваша заявка на доступ к боту отправлена администратору.\n\n"
            "Пожалуйста, дождитесь одобрения.\n"
            "Мы уведомим вас, когда заявка будет обработана."
        )

        # Уведомляем администратора
        from config.config import ADMIN_ID
        from aiogram import Bot
        bot = message.bot

        try:
            from keyboards.admin_kb import get_request_actions
            await bot.send_message(
                ADMIN_ID,
                f"🆕 Новая заявка на доступ!\n\n"
                f"{format_user_info(user)}",
                reply_markup=get_request_actions(user.id)
            )
        except Exception as e:
            # Если не удалось отправить уведомление админу, просто логируем
            print(f"Не удалось отправить уведомление администратору: {e}")


@router.message(Command("help"))
async def cmd_help(message: Message, **kwargs):
    """Обработчик команды /help"""
    is_admin: bool = kwargs.get('is_admin', False)
    is_approved: bool = kwargs.get('is_approved', False)

    if is_admin:
        help_text = """
ℹ️ Справка для администратора

📋 Заявки - просмотр и обработка заявок пользователей
🏆 Номинации - управление номинациями и вариантами ответов
📊 Статистика - просмотр результатов голосования
👥 Пользователи - список всех пользователей

Команды:
/start - главное меню
/help - эта справка
/admin - админ-панель
"""
    elif is_approved:
        help_text = """
ℹ️ Справка

🗳 Голосовать - перейти к списку номинаций и проголосовать
📝 Мои голоса - посмотреть за кого вы проголосовали

Вы можете изменить свой выбор в течение 14 дней после первого голосования.

Команды:
/start - главное меню
/help - эта справка
"""
    else:
        help_text = """
ℹ️ Справка

Вам необходимо дождаться одобрения вашей заявки администратором.
После одобрения вы сможете участвовать в голосованиях.

Команды:
/start - проверить статус заявки
/help - эта справка
"""

    await message.answer(help_text)


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext, **kwargs):
    """Обработчик команды /admin (только для администратора)"""
    is_admin: bool = kwargs['is_admin']

    if not is_admin:
        await message.answer("❌ У вас нет прав для выполнения этой команды.")
        return

    await cmd_start(message, state, **kwargs)
