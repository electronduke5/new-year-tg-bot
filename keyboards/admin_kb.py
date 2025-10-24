"""
Клавиатуры для администратора
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def get_admin_main_menu(pending_requests_count: int = 0) -> ReplyKeyboardMarkup:
    """Главное меню администратора"""
    kb = [
        [KeyboardButton(text=f"📋 Заявки ({pending_requests_count})")],
        [KeyboardButton(text="🏆 Номинации")],
        [KeyboardButton(text="📊 Статистика")],
        [KeyboardButton(text="👥 Пользователи")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)


def get_request_actions(request_id: int) -> InlineKeyboardMarkup:
    """Кнопки для работы с заявкой"""
    kb = [
        [
            InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_req_{request_id}"),
            InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_req_{request_id}")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_nominations_menu() -> InlineKeyboardMarkup:
    """Меню управления номинациями"""
    kb = [
        [InlineKeyboardButton(text="➕ Создать номинацию", callback_data="create_nomination")],
        [InlineKeyboardButton(text="📋 Список номинаций", callback_data="list_nominations")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_nomination_list(nominations: list) -> InlineKeyboardMarkup:
    """Список номинаций с кнопками управления"""
    kb = []
    for nom in nominations:
        status_icon = "✅" if nom['is_active'] else "🔴"
        kb.append([
            InlineKeyboardButton(
                text=f"{status_icon} {nom['title']}",
                callback_data=f"nom_manage_{nom['id']}"
            )
        ])
    kb.append([InlineKeyboardButton(text="◀️ Назад", callback_data="nominations_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_nomination_manage(nomination_id: int, is_active: bool) -> InlineKeyboardMarkup:
    """Управление конкретной номинацией"""
    status_text = "🔴 Деактивировать" if is_active else "✅ Активировать"
    kb = [
        [InlineKeyboardButton(text="➕ Добавить вариант", callback_data=f"add_option_{nomination_id}")],
        [InlineKeyboardButton(text="📝 Список вариантов", callback_data=f"list_options_{nomination_id}")],
        [InlineKeyboardButton(text=status_text, callback_data=f"toggle_nom_{nomination_id}")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data=f"stats_nom_{nomination_id}")],
        [InlineKeyboardButton(text="🗑 Удалить номинацию", callback_data=f"delete_nom_{nomination_id}")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="list_nominations")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_options_list(nomination_id: int, options: list) -> InlineKeyboardMarkup:
    """Список вариантов ответов с кнопками удаления"""
    kb = []
    for opt in options:
        kb.append([
            InlineKeyboardButton(
                text=f"❌ {opt['text']}",
                callback_data=f"del_opt_{opt['id']}"
            )
        ])
    kb.append([InlineKeyboardButton(text="◀️ Назад", callback_data=f"nom_manage_{nomination_id}")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_confirm_delete(nomination_id: int) -> InlineKeyboardMarkup:
    """Подтверждение удаления номинации"""
    kb = [
        [
            InlineKeyboardButton(text="✅ Да, удалить", callback_data=f"confirm_del_nom_{nomination_id}"),
            InlineKeyboardButton(text="❌ Отмена", callback_data=f"nom_manage_{nomination_id}")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_stats_menu() -> InlineKeyboardMarkup:
    """Меню статистики"""
    kb = [
        [InlineKeyboardButton(text="📊 Общая статистика", callback_data="stats_general")],
        [InlineKeyboardButton(text="🏆 По номинациям", callback_data="stats_nominations")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_stats_nominations_list(nominations: list) -> InlineKeyboardMarkup:
    """Список номинаций для просмотра статистики"""
    kb = []
    for nom in nominations:
        kb.append([
            InlineKeyboardButton(
                text=nom['title'],
                callback_data=f"stats_nom_{nom['id']}"
            )
        ])
    kb.append([InlineKeyboardButton(text="◀️ Назад", callback_data="stats_menu")])
    return InlineKeyboardMarkup(inline_keyboard=kb)


def get_back_button(callback_data: str) -> InlineKeyboardMarkup:
    """Универсальная кнопка "Назад" """
    kb = [[InlineKeyboardButton(text="◀️ Назад", callback_data=callback_data)]]
    return InlineKeyboardMarkup(inline_keyboard=kb)
