"""
Обработчики для пользователей
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.database import Database
from keyboards import user_kb

router = Router()


# ========== Проверка доступа ==========

async def check_approved(message: Message, is_approved: bool) -> bool:
    """Проверить, одобрен ли пользователь"""
    if not is_approved:
        await message.answer(
            "❌ У вас нет доступа к боту.\n\n"
            "Пожалуйста, дождитесь одобрения вашей заявки администратором."
        )
        return False
    return True


async def check_approved_callback(callback: CallbackQuery, **kwargs) -> bool:
    """Проверить, одобрен ли пользователь (для callback)"""
    db = kwargs.get("db")
    is_approved = kwargs.get("is_approved", False)

    if not is_approved:
        await callback.answer(
            "❌ У вас нет доступа к боту.",
            show_alert=True
        )
        return False
    return True


# ========== Голосование ==========

@router.message(F.text == "🗳 Голосовать")
async def start_voting(message: Message, state: FSMContext, **kwargs):
    """Начать голосование"""
    db = kwargs.get("db")
    is_approved = kwargs.get("is_approved", False)

    if not await check_approved(message, is_approved):
        return

    # Очищаем состояние
    await state.clear()

    # Получаем список активных номинаций
    nominations = await db.get_nominations(only_active=True)

    if not nominations:
        await message.answer(
            "🏆 Пока нет доступных номинаций для голосования.\n\n"
            "Администратор еще не создал номинации."
        )
        return

    # Получаем информацию о голосах пользователя
    user = await db.get_user_by_tg_id(message.from_user.id)
    user_votes = await db.get_user_votes(user['id'])

    # Создаем словарь {nomination_id: True} для уже проголосованных номинаций
    voted_nominations = {vote['nomination_id']: True for vote in user_votes}

    keyboard = user_kb.get_nominations_list(nominations, voted_nominations)

    await message.answer(
        "🏆 Доступные номинации:\n\n"
        "Выберите номинацию для голосования.\n"
        "✅ - вы уже проголосовали в этой номинации",
        reply_markup=keyboard
    )


@router.callback_query(F.data == "back_to_nominations")
async def back_to_nominations(callback: CallbackQuery, **kwargs):
    """Вернуться к списку номинаций"""
    db = kwargs.get("db")
    is_approved = kwargs.get("is_approved", False)

    if not await check_approved_callback(callback, **kwargs):
        return

    # Получаем список активных номинаций
    nominations = await db.get_nominations(only_active=True)

    if not nominations:
        await callback.message.edit_text(
            "🏆 Пока нет доступных номинаций для голосования."
        )
        await callback.answer()
        return

    # Получаем информацию о голосах пользователя
    user = await db.get_user_by_tg_id(callback.from_user.id)
    user_votes = await db.get_user_votes(user['id'])

    # Создаем словарь {nomination_id: True} для уже проголосованных номинаций
    voted_nominations = {vote['nomination_id']: True for vote in user_votes}

    keyboard = user_kb.get_nominations_list(nominations, voted_nominations)

    await callback.message.edit_text(
        "🏆 Доступные номинации:\n\n"
        "Выберите номинацию для голосования.\n"
        "✅ - вы уже проголосовали в этой номинации",
        reply_markup=keyboard
    )
    await callback.answer()


@router.callback_query(F.data.startswith("vote_nom_"))
async def show_nomination_options(callback: CallbackQuery, **kwargs):
    """Показать варианты ответов для номинации"""
    db = kwargs.get("db")
    is_approved = kwargs.get("is_approved", False)

    if not await check_approved_callback(callback, **kwargs):
        return

    nomination_id = int(callback.data.split("_")[2])

    # Получаем номинацию
    nomination = await db.get_nomination_by_id(nomination_id)

    if not nomination:
        await callback.answer("Номинация не найдена.", show_alert=True)
        return

    if not nomination['is_active']:
        await callback.answer("Эта номинация больше не активна.", show_alert=True)
        return

    # Получаем варианты ответов
    options = await db.get_options(nomination_id)

    if not options:
        await callback.answer(
            "В этой номинации пока нет вариантов ответа.",
            show_alert=True
        )
        return

    # Получаем информацию о пользователе и его текущем голосе
    user = await db.get_user_by_tg_id(callback.from_user.id)
    current_vote = await db.get_user_vote(user['id'], nomination_id)

    current_option_id = current_vote['option_id'] if current_vote else None

    # Проверяем, может ли пользователь изменить голос
    can_change, message_text = await db.can_change_vote(user['id'], nomination_id)

    description = f"\n\n📄 {nomination['description']}" if nomination['description'] else ""

    message = f"🏆 {nomination['title']}{description}\n\n"

    if current_vote:
        if can_change:
            message += f"ℹ️ {message_text}\n\n"
        else:
            message += f"⚠️ {message_text}\n\n"
            await callback.message.edit_text(
                message + "Вы не можете изменить свой выбор.",
                reply_markup=user_kb.get_back_to_nominations()
            )
            await callback.answer()
            return

    message += "Выберите вариант:"

    keyboard = user_kb.get_options_for_voting(nomination_id, options, current_option_id)

    await callback.message.edit_text(message, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("vote_"))
async def process_vote(callback: CallbackQuery, **kwargs):
    """Обработать голос пользователя"""
    db = kwargs.get("db")
    is_approved = kwargs.get("is_approved", False)

    if not await check_approved_callback(callback, **kwargs):
        return

    # Парсим данные: vote_{nomination_id}_{option_id}
    parts = callback.data.split("_")
    if len(parts) != 3:
        await callback.answer("Ошибка обработки голоса.", show_alert=True)
        return

    nomination_id = int(parts[1])
    option_id = int(parts[2])

    # Получаем пользователя
    user = await db.get_user_by_tg_id(callback.from_user.id)

    # Проверяем, может ли пользователь изменить голос
    can_change, message_text = await db.can_change_vote(user['id'], nomination_id)

    if not can_change:
        await callback.answer(message_text, show_alert=True)
        return

    # Сохраняем голос
    await db.save_vote(user['id'], nomination_id, option_id)

    # Получаем информацию о выбранном варианте
    options = await db.get_options(nomination_id)
    selected_option = next((opt for opt in options if opt['id'] == option_id), None)

    nomination = await db.get_nomination_by_id(nomination_id)

    if selected_option:
        await callback.message.edit_text(
            f"✅ Ваш голос сохранен!\n\n"
            f"🏆 {nomination['title']}\n"
            f"📝 Ваш выбор: {selected_option['text']}\n\n"
            f"Вы можете изменить свой выбор в течение 14 дней.",
            reply_markup=user_kb.get_vote_confirm(nomination_id)
        )

    await callback.answer("Голос сохранен!")


# ========== Просмотр своих голосов ==========

@router.message(F.text == "📝 Мои голоса")
async def show_my_votes(message: Message, **kwargs):
    """Показать голоса пользователя"""
    db = kwargs.get("db")
    is_approved = kwargs.get("is_approved", False)

    if not await check_approved(message, is_approved):
        return

    # Получаем пользователя
    user = await db.get_user_by_tg_id(message.from_user.id)

    # Получаем голоса пользователя
    votes = await db.get_user_votes(user['id'])

    if not votes:
        await message.answer(
            "📝 Вы еще не проголосовали ни в одной номинации.\n\n"
            "Используйте кнопку '🗳 Голосовать' для участия в голосовании."
        )
        return

    message_text = "📝 Ваши голоса:\n\n"

    for vote in votes:
        message_text += f"🏆 {vote['nomination_title']}\n"
        message_text += f"   Ваш выбор: {vote['option_text']}\n"
        message_text += f"   Дата: {vote['voted_at'][:10]}\n"

        # Проверяем, можно ли еще изменить голос
        can_change, change_message = await db.can_change_vote(user['id'], vote['nomination_id'])
        if can_change and "осталось" in change_message:
            message_text += f"   ⏰ {change_message}\n"

        message_text += "\n"

    await message.answer(message_text)


@router.callback_query(F.data == "my_votes")
async def show_my_votes_callback(callback: CallbackQuery, **kwargs):
    """Показать голоса пользователя (callback)"""
    db = kwargs.get("db")
    is_approved = kwargs.get("is_approved", False)

    if not await check_approved_callback(callback, **kwargs):
        return

    # Получаем пользователя
    user = await db.get_user_by_tg_id(callback.from_user.id)

    # Получаем голоса пользователя
    votes = await db.get_user_votes(user['id'])

    if not votes:
        await callback.message.edit_text(
            "📝 Вы еще не проголосовали ни в одной номинации.",
            reply_markup=user_kb.get_back_to_nominations()
        )
        await callback.answer()
        return

    message_text = "📝 Ваши голоса:\n\n"

    for vote in votes:
        message_text += f"🏆 {vote['nomination_title']}\n"
        message_text += f"   Ваш выбор: {vote['option_text']}\n"
        message_text += f"   Дата: {vote['voted_at'][:10]}\n"

        # Проверяем, можно ли еще изменить голос
        can_change, change_message = await db.can_change_vote(user['id'], vote['nomination_id'])
        if can_change and "осталось" in change_message:
            message_text += f"   ⏰ {change_message}\n"

        message_text += "\n"

    await callback.message.edit_text(
        message_text,
        reply_markup=user_kb.get_back_to_nominations()
    )
    await callback.answer()


# ========== Помощь ==========

@router.message(F.text == "ℹ️ Помощь")
async def show_help(message: Message, **kwargs):
    """Показать справку"""
    is_approved = kwargs.get("is_approved", False)

    if not await check_approved(message, is_approved):
        return

    help_text = """ℹ️ Справка

🗳 Голосовать - перейти к списку номинаций и проголосовать
📝 Мои голоса - посмотреть за кого вы проголосовали

Вы можете изменить свой выбор в течение 14 дней после первого голосования.

Команды:
/start - главное меню
/help - эта справка
"""

    await message.answer(help_text)
