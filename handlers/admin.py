"""
Обработчики для администратора
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database.database import Database
from keyboards import admin_kb
from utils.helpers import format_user_info, format_stats_message, format_nomination_stats

router = Router()


# FSM для создания номинаций и вариантов
class NominationStates(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_option = State()


class OptionStates(StatesGroup):
    waiting_for_option_text = State()


# ========== Проверка прав администратора ==========

async def check_admin(callback: CallbackQuery, **kwargs) -> bool:
    """Проверить права администратора"""
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        await callback.answer("❌ У вас нет прав для выполнения этого действия.", show_alert=True)
        return False
    return True


# ========== Обработка заявок ==========

@router.message(F.text.contains("Заявки"))
async def show_requests(message: Message, **kwargs):
    """Показать список заявок"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        await message.answer("❌ У вас нет прав для выполнения этого действия.")
        return

    requests = await db.get_pending_requests()

    if not requests:
        await message.answer("📋 Нет ожидающих заявок.")
        return

    for req in requests:
        from aiogram.types import User as TelegramUser

        # Создаем временный объект пользователя для форматирования
        class TempUser:
            def __init__(self, tg_id, username, full_name):
                self.id = tg_id
                self.username = username
                self.full_name = full_name

        temp_user = TempUser(req['tg_id'], req['username'], req['full_name'])

        await message.answer(
            f"🆕 Новая заявка\n\n"
            f"{format_user_info(temp_user)}\n"
            f"📅 Дата: {req['created_at']}",
            reply_markup=admin_kb.get_request_actions(req['id'])
        )


@router.callback_query(F.data.startswith("approve_req_"))
async def approve_request(callback: CallbackQuery, **kwargs):
    """Одобрить заявку"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    request_id = int(callback.data.split("_")[2])

    # Получаем информацию о заявке
    requests = await db.get_pending_requests()
    request = next((r for r in requests if r['id'] == request_id), None)

    if not request:
        await callback.answer("Заявка не найдена или уже обработана.", show_alert=True)
        await callback.message.delete()
        return

    # Одобряем заявку
    await db.approve_request(request_id)

    # Уведомляем пользователя
    try:
        await callback.bot.send_message(
            request['tg_id'],
            "✅ Ваша заявка одобрена!\n\n"
            "Теперь вы можете участвовать в голосованиях.\n"
            "Используйте /start для начала работы."
        )
    except Exception as e:
        print(f"Не удалось уведомить пользователя: {e}")

    await callback.message.edit_text(
        f"{callback.message.text}\n\n✅ Заявка одобрена"
    )
    await callback.answer("Заявка одобрена!")


@router.callback_query(F.data.startswith("reject_req_"))
async def reject_request(callback: CallbackQuery, **kwargs):
    """Отклонить заявку"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    request_id = int(callback.data.split("_")[2])

    # Получаем информацию о заявке
    requests = await db.get_pending_requests()
    request = next((r for r in requests if r['id'] == request_id), None)

    if not request:
        await callback.answer("Заявка не найдена или уже обработана.", show_alert=True)
        await callback.message.delete()
        return

    # Отклоняем заявку
    await db.reject_request(request_id)

    # Уведомляем пользователя
    try:
        await callback.bot.send_message(
            request['tg_id'],
            "❌ К сожалению, ваша заявка была отклонена."
        )
    except Exception as e:
        print(f"Не удалось уведомить пользователя: {e}")

    await callback.message.edit_text(
        f"{callback.message.text}\n\n❌ Заявка отклонена"
    )
    await callback.answer("Заявка отклонена.")


# ========== Управление номинациями ==========

@router.message(F.text == "🏆 Номинации")
async def nominations_menu(message: Message, **kwargs):
    """Меню управления номинациями"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        await message.answer("❌ У вас нет прав для выполнения этого действия.")
        return

    await message.answer(
        "🏆 Управление номинациями\n\n"
        "Выберите действие:",
        reply_markup=admin_kb.get_nominations_menu()
    )


@router.callback_query(F.data == "nominations_menu")
async def nominations_menu_callback(callback: CallbackQuery, **kwargs):
    """Меню управления номинациями (callback)"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    await callback.message.edit_text(
        "🏆 Управление номинациями\n\n"
        "Выберите действие:",
        reply_markup=admin_kb.get_nominations_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "create_nomination")
async def create_nomination_start(callback: CallbackQuery, state: FSMContext, **kwargs):
    """Начать создание номинации"""
    if not await check_admin(callback, **kwargs):
        return

    await state.set_state(NominationStates.waiting_for_title)
    await callback.message.answer("📝 Введите название номинации:")
    await callback.answer()


@router.message(NominationStates.waiting_for_title)
async def process_nomination_title(message: Message, state: FSMContext, **kwargs):
    """Обработать название номинации"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        return

    title = message.text.strip()

    if len(title) > 200:
        await message.answer("❌ Название слишком длинное. Максимум 200 символов.")
        return

    await state.update_data(title=title)
    await state.set_state(NominationStates.waiting_for_description)
    await message.answer(
        f"✅ Название: {title}\n\n"
        f"📝 Введите описание номинации (или отправьте \"-\" чтобы пропустить):"
    )


@router.message(NominationStates.waiting_for_description)
async def process_nomination_description(message: Message, state: FSMContext, **kwargs):
    """Обработать описание номинации"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        return

    description = message.text.strip()

    if description == "-":
        description = None

    data = await state.get_data()
    title = data['title']

    # Создаем номинацию
    nomination_id = await db.create_nomination(title, description)

    await state.clear()

    await message.answer(
        f"✅ Номинация создана!\n\n"
        f"🏆 {title}\n"
        f"{'📄 ' + description if description else '(без описания)'}\n\n"
        f"Теперь добавьте варианты ответов для этой номинации.",
        reply_markup=admin_kb.get_nomination_manage(nomination_id, True)
    )


@router.callback_query(F.data == "list_nominations")
async def list_nominations(callback: CallbackQuery, **kwargs):
    """Показать список номинаций"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nominations = await db.get_nominations()

    if not nominations:
        await callback.answer("Нет созданных номинаций.", show_alert=True)
        return

    await callback.message.edit_text(
        "🏆 Список номинаций:\n\n"
        "Выберите номинацию для управления:",
        reply_markup=admin_kb.get_nomination_list(nominations)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("nom_manage_"))
async def manage_nomination(callback: CallbackQuery, **kwargs):
    """Управление номинацией"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[2])
    nomination = await db.get_nomination_by_id(nomination_id)

    if not nomination:
        await callback.answer("Номинация не найдена.", show_alert=True)
        return

    status = "✅ Активна" if nomination['is_active'] else "🔴 Неактивна"

    await callback.message.edit_text(
        f"🏆 {nomination['title']}\n\n"
        f"📄 {nomination['description'] or '(без описания)'}\n"
        f"📌 Статус: {status}\n\n"
        f"Выберите действие:",
        reply_markup=admin_kb.get_nomination_manage(nomination_id, nomination['is_active'])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("toggle_nom_"))
async def toggle_nomination(callback: CallbackQuery, **kwargs):
    """Переключить статус номинации"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[2])
    await db.toggle_nomination_status(nomination_id)

    nomination = await db.get_nomination_by_id(nomination_id)
    status = "✅ Активна" if nomination['is_active'] else "🔴 Неактивна"

    await callback.message.edit_text(
        f"🏆 {nomination['title']}\n\n"
        f"📄 {nomination['description'] or '(без описания)'}\n"
        f"📌 Статус: {status}\n\n"
        f"Выберите действие:",
        reply_markup=admin_kb.get_nomination_manage(nomination_id, nomination['is_active'])
    )
    await callback.answer(f"Статус изменен: {status}")


@router.callback_query(F.data.startswith("delete_nom_"))
async def confirm_delete_nomination(callback: CallbackQuery, **kwargs):
    """Подтверждение удаления номинации"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[2])

    await callback.message.edit_text(
        "⚠️ Вы уверены, что хотите удалить эту номинацию?\n\n"
        "Это действие нельзя отменить. Все варианты ответов и голоса также будут удалены.",
        reply_markup=admin_kb.get_confirm_delete(nomination_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_del_nom_"))
async def delete_nomination(callback: CallbackQuery, **kwargs):
    """Удалить номинацию"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[3])
    await db.delete_nomination(nomination_id)

    await callback.message.edit_text("✅ Номинация удалена.")
    await callback.answer("Номинация удалена.")


# ========== Управление вариантами ответов ==========

@router.callback_query(F.data.startswith("add_option_"))
async def add_option_start(callback: CallbackQuery, state: FSMContext, **kwargs):
    """Начать добавление варианта ответа"""
    if not await check_admin(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[2])
    await state.update_data(nomination_id=nomination_id)
    await state.set_state(OptionStates.waiting_for_option_text)

    await callback.message.answer("📝 Введите текст варианта ответа:")
    await callback.answer()


@router.message(OptionStates.waiting_for_option_text)
async def process_option_text(message: Message, state: FSMContext, **kwargs):
    """Обработать текст варианта ответа"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        return

    option_text = message.text.strip()

    if len(option_text) > 200:
        await message.answer("❌ Текст слишком длинный. Максимум 200 символов.")
        return

    data = await state.get_data()
    nomination_id = data['nomination_id']

    # Создаем вариант ответа
    await db.create_option(nomination_id, option_text)

    await state.clear()

    nomination = await db.get_nomination_by_id(nomination_id)

    await message.answer(
        f"✅ Вариант ответа добавлен!\n\n"
        f"📝 {option_text}",
        reply_markup=admin_kb.get_nomination_manage(nomination_id, nomination['is_active'])
    )


@router.callback_query(F.data.startswith("list_options_"))
async def list_options(callback: CallbackQuery, **kwargs):
    """Показать список вариантов ответов"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[2])
    options = await db.get_options(nomination_id)

    if not options:
        await callback.answer("В этой номинации пока нет вариантов ответа.", show_alert=True)
        return

    await callback.message.edit_text(
        "📝 Список вариантов ответов:\n\n"
        "Нажмите на вариант, чтобы удалить его:",
        reply_markup=admin_kb.get_options_list(nomination_id, options)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("del_opt_"))
async def delete_option(callback: CallbackQuery, **kwargs):
    """Удалить вариант ответа"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    option_id = int(callback.data.split("_")[2])
    await db.delete_option(option_id)

    await callback.answer("✅ Вариант ответа удален.")

    # Обновляем список (нужно получить nomination_id)
    # Для простоты просто уведомляем
    await callback.message.edit_text(
        "✅ Вариант ответа удален.\n\n"
        "Вернитесь к управлению номинацией."
    )


# ========== Статистика ==========

@router.message(F.text == "📊 Статистика")
async def stats_menu(message: Message, **kwargs):
    """Меню статистики"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        await message.answer("❌ У вас нет прав для выполнения этого действия.")
        return

    await message.answer(
        "📊 Статистика\n\n"
        "Выберите тип статистики:",
        reply_markup=admin_kb.get_stats_menu()
    )


@router.callback_query(F.data == "stats_menu")
async def stats_menu_callback(callback: CallbackQuery, **kwargs):
    """Меню статистики (callback)"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    await callback.message.edit_text(
        "📊 Статистика\n\n"
        "Выберите тип статистики:",
        reply_markup=admin_kb.get_stats_menu()
    )
    await callback.answer()


@router.callback_query(F.data == "stats_general")
async def show_general_stats(callback: CallbackQuery, **kwargs):
    """Показать общую статистику"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    stats = await db.get_general_stats()
    message_text = format_stats_message(stats)

    await callback.message.edit_text(
        message_text,
        reply_markup=admin_kb.get_back_button("stats_menu")
    )
    await callback.answer()


@router.callback_query(F.data == "stats_nominations")
async def show_nominations_for_stats(callback: CallbackQuery, **kwargs):
    """Показать список номинаций для статистики"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nominations = await db.get_nominations(only_active=False)

    if not nominations:
        await callback.answer("Нет созданных номинаций.", show_alert=True)
        return

    await callback.message.edit_text(
        "📊 Выберите номинацию для просмотра статистики:",
        reply_markup=admin_kb.get_stats_nominations_list(nominations)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("stats_nom_"))
async def show_nomination_stats(callback: CallbackQuery, **kwargs):
    """Показать статистику по номинации"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[2])
    nomination = await db.get_nomination_by_id(nomination_id)

    if not nomination:
        await callback.answer("Номинация не найдена.", show_alert=True)
        return

    stats = await db.get_nomination_stats(nomination_id)
    message_text = format_nomination_stats(nomination['title'], stats)

    await callback.message.edit_text(
        message_text,
        reply_markup=admin_kb.get_back_button("stats_nominations")
    )
    await callback.answer()


# ========== Пользователи ==========

@router.message(F.text == "👥 Пользователи")
async def show_users(message: Message, **kwargs):
    """Показать список пользователей"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not is_admin:
        await message.answer("❌ У вас нет прав для выполнения этого действия.")
        return

    users = await db.get_all_users()

    if not users:
        await message.answer("📋 Нет зарегистрированных пользователей.")
        return

    message_text = "👥 Список пользователей:\n\n"

    for user in users:
        status = "✅" if user['is_approved'] else "⏳"
        username = f"@{user['username']}" if user['username'] else "(нет username)"
        message_text += f"{status} {user['full_name']} {username}\n"
        message_text += f"   ID: {user['tg_id']}\n\n"

    await message.answer(message_text)


# ========== Навигация ==========

@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, **kwargs):
    """Вернуться в главное меню"""
    db = kwargs.get("db")
    is_admin = kwargs.get("is_admin", False)

    if not await check_admin(callback, **kwargs):
        return

    pending_requests = await db.get_pending_requests()

    await callback.message.edit_text(
        f"👋 Главное меню администратора\n\n"
        f"📋 Ожидающих заявок: {len(pending_requests)}",
        reply_markup=admin_kb.get_admin_main_menu(len(pending_requests))
    )
    await callback.answer()
