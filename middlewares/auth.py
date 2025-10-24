"""
Middleware для проверки доступа пользователей
"""

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from config.config import ADMIN_ID


class AuthMiddleware(BaseMiddleware):
    """Middleware для проверки прав доступа"""

    def __init__(self, db):
        super().__init__()
        self.db = db

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        """
        Проверяет права пользователя перед выполнением обработчика
        """
        user = event.from_user

        # Добавляем информацию о базе данных в data
        data['db'] = self.db

        # Проверяем, является ли пользователь администратором
        data['is_admin'] = user.id == ADMIN_ID

        # Для администратора всегда разрешаем доступ
        if data['is_admin']:
            return await handler(event, data)

        # Для обычных пользователей проверяем статус одобрения
        user_data = await self.db.get_user_by_tg_id(user.id)

        if user_data:
            data['is_approved'] = user_data['is_approved']
        else:
            data['is_approved'] = False

        # Пропускаем обработчик
        return await handler(event, data)
