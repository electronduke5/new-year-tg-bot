"""
Клавиатуры для пользователей
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def get_user_main_menu() -> ReplyKeyboardMarkup:
    """Главное меню пользователя"""
    kb = [
        [KeyboardButton(text="🗳 Голосовать")],
        [KeyboardButton(text="📝 Мои голоса")],
        [KeyboardButton(text="ℹ️ Помощь")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_nominations_list(nominations: list, user_votes: dict = None) -> InlineKeyboardMarkup:
    """Список номинаций для голосования

    Args:
        nominations: список номинаций
        user_votes: словарь {nomination_id: True} с информацией о том, в каких номинациях пользователь голосовал
    """
    kb = []
    user_votes = user_votes or {}

    for nom in nominations:
        # Добавляем галочку, если пользователь уже голосовал в этой номинации
        check_mark = "✅ " if user_votes.get(nom['id']) else ""
        kb.append([
            InlineKeyboardButton(
                text=f"{check_mark}{nom['title']}",
                callback_data=f"vote_nom_{nom['id']}"
            )
        ])

    if not kb:
        return None

    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_options_for_voting(nomination_id: int, options: list, current_vote_option_id: int = None) -> InlineKeyboardMarkup:
    """Список вариантов ответов для голосования

    Args:
        nomination_id: ID номинации
        options: список вариантов ответов
        current_vote_option_id: ID варианта, за который уже проголосовал пользователь (если есть)
    """
    kb = []

    for opt in options:
        # Добавляем галочку к текущему выбору
        check_mark = "☑️ " if opt['id'] == current_vote_option_id else ""
        kb.append([
            InlineKeyboardButton(
                text=f"{check_mark}{opt['text']}",
                callback_data=f"vote_{nomination_id}_{opt['id']}"
            )
        ])

    kb.append([InlineKeyboardButton(text="◀️ Назад к номинациям", callback_data="back_to_nominations")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_vote_confirm(nomination_id: int) -> InlineKeyboardMarkup:
    """Кнопки после голосования"""
    kb = [
        [InlineKeyboardButton(text="◀️ К номинациям", callback_data="back_to_nominations")],
        [InlineKeyboardButton(text="📝 Мои голоса", callback_data="my_votes")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_back_to_nominations() -> InlineKeyboardMarkup:
    """Кнопка возврата к списку номинаций"""
    kb = [[InlineKeyboardButton(text="◀️ К номинациям", callback_data="back_to_nominations")]]
    return InlineKeyboardMarkup(inline_keyboard=kb)
