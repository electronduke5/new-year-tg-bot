"""
Вспомогательные функции
"""

from aiogram.types import User as TelegramUser


def get_user_mention(user: TelegramUser) -> str:
    """Получить упоминание пользователя для сообщения"""
    if user.username:
        return f"@{user.username}"
    return user.full_name


def format_user_info(user: TelegramUser) -> str:
    """Форматировать информацию о пользователе"""
    info = f"👤 Имя: {user.full_name}\n"
    if user.username:
        info += f"📱 Username: @{user.username}\n"
    info += f"🆔 ID: {user.id}"
    return info


def format_stats_message(stats: dict) -> str:
    """Форматировать сообщение с общей статистикой"""
    return f"""📊 Общая статистика

👥 Пользователи:
  • Всего: {stats['total_users']}
  • Одобренных: {stats['approved_users']}
  • Проголосовавших: {stats['voted_users']} ({stats['vote_percentage']}%)

🏆 Номинации:
  • Всего: {stats['total_nominations']}
  • Активных: {stats['active_nominations']}

🗳 Всего голосов: {stats['total_votes']}
"""


def format_nomination_stats(nomination_title: str, stats: dict) -> str:
    """Форматировать статистику по номинации"""
    message = f"📊 Статистика: {nomination_title}\n\n"
    message += f"Всего голосов: {stats['total_votes']}\n\n"

    if stats['total_votes'] == 0:
        message += "Пока никто не проголосовал в этой номинации."
        return message

    for idx, option_stat in enumerate(stats['options'], 1):
        message += f"{idx}. {option_stat['option']}\n"
        message += f"   Голосов: {option_stat['votes']} ({option_stat['percentage']}%)\n"

        if option_stat['voters']:
            voters_list = []
            for voter in option_stat['voters']:
                if voter['username']:
                    voters_list.append(f"@{voter['username']}")
                else:
                    voters_list.append(voter['full_name'])
            message += f"   Проголосовали: {', '.join(voters_list)}\n"

        message += "\n"

    return message


def truncate_text(text: str, max_length: int = 50) -> str:
    """Обрезать текст до максимальной длины"""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + "..."
