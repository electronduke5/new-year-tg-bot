"""
Класс для работы с базой данных SQLite
"""

import aiosqlite
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Tuple
from config.config import VOTE_EDIT_PERIOD_DAYS
from database.models import (
    CREATE_USERS_TABLE,
    CREATE_ACCESS_REQUESTS_TABLE,
    CREATE_NOMINATIONS_TABLE,
    CREATE_OPTIONS_TABLE,
    CREATE_VOTES_TABLE
)


class Database:
    def __init__(self, db_path: str = 'bot.db'):
        self.db_path = db_path

    async def init_db(self):
        """Инициализация базы данных и создание таблиц"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(CREATE_USERS_TABLE)
            await db.execute(CREATE_ACCESS_REQUESTS_TABLE)
            await db.execute(CREATE_NOMINATIONS_TABLE)
            await db.execute(CREATE_OPTIONS_TABLE)
            await db.execute(CREATE_VOTES_TABLE)
            await db.commit()

    # ========== Методы для работы с пользователями ==========

    async def get_user_by_tg_id(self, tg_id: int) -> Optional[Dict]:
        """Получить пользователя по Telegram ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM users WHERE tg_id = ?",
                (tg_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def create_user(self, tg_id: int, username: str = None, full_name: str = None) -> int:
        """Создать нового пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO users (tg_id, username, full_name, is_approved)
                VALUES (?, ?, ?, FALSE)
                """,
                (tg_id, username, full_name)
            )
            await db.commit()
            return cursor.lastrowid

    async def is_user_approved(self, tg_id: int) -> bool:
        """Проверить, одобрен ли пользователь"""
        user = await self.get_user_by_tg_id(tg_id)
        return user['is_approved'] if user else False

    async def approve_user(self, tg_id: int):
        """Одобрить пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "UPDATE users SET is_approved = TRUE WHERE tg_id = ?",
                (tg_id,)
            )
            await db.commit()

    async def get_all_users(self) -> List[Dict]:
        """Получить всех пользователей"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute("SELECT * FROM users ORDER BY created_at DESC")
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # ========== Методы для работы с заявками ==========

    async def create_access_request(self, tg_id: int, username: str = None, full_name: str = None) -> int:
        """Создать заявку на доступ"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO access_requests (tg_id, username, full_name, status)
                VALUES (?, ?, ?, 'pending')
                """,
                (tg_id, username, full_name)
            )
            await db.commit()
            return cursor.lastrowid

    async def get_pending_requests(self) -> List[Dict]:
        """Получить список ожидающих заявок"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT * FROM access_requests
                WHERE status = 'pending'
                ORDER BY created_at ASC
                """
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def approve_request(self, request_id: int):
        """Одобрить заявку"""
        async with aiosqlite.connect(self.db_path) as db:
            # Получаем tg_id из заявки
            cursor = await db.execute(
                "SELECT tg_id FROM access_requests WHERE id = ?",
                (request_id,)
            )
            result = await cursor.fetchone()
            if not result:
                return

            tg_id = result[0]

            # Обновляем статус заявки
            await db.execute(
                """
                UPDATE access_requests
                SET status = 'approved', processed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (request_id,)
            )

            # Одобряем пользователя
            await db.execute(
                "UPDATE users SET is_approved = TRUE WHERE tg_id = ?",
                (tg_id,)
            )
            await db.commit()

    async def reject_request(self, request_id: int):
        """Отклонить заявку"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE access_requests
                SET status = 'rejected', processed_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (request_id,)
            )
            await db.commit()

    async def has_pending_request(self, tg_id: int) -> bool:
        """Проверить, есть ли у пользователя ожидающая заявка"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                SELECT COUNT(*) FROM access_requests
                WHERE tg_id = ? AND status = 'pending'
                """,
                (tg_id,)
            )
            result = await cursor.fetchone()
            return result[0] > 0

    # ========== Методы для работы с номинациями ==========

    async def create_nomination(self, title: str, description: str = None) -> int:
        """Создать номинацию"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO nominations (title, description, is_active)
                VALUES (?, ?, TRUE)
                """,
                (title, description)
            )
            await db.commit()
            return cursor.lastrowid

    async def get_nominations(self, only_active: bool = False) -> List[Dict]:
        """Получить список номинаций"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if only_active:
                cursor = await db.execute(
                    "SELECT * FROM nominations WHERE is_active = TRUE ORDER BY created_at DESC"
                )
            else:
                cursor = await db.execute(
                    "SELECT * FROM nominations ORDER BY created_at DESC"
                )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_nomination_by_id(self, nomination_id: int) -> Optional[Dict]:
        """Получить номинацию по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM nominations WHERE id = ?",
                (nomination_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def update_nomination(self, nomination_id: int, title: str = None, description: str = None):
        """Обновить номинацию"""
        async with aiosqlite.connect(self.db_path) as db:
            if title:
                await db.execute(
                    "UPDATE nominations SET title = ? WHERE id = ?",
                    (title, nomination_id)
                )
            if description is not None:
                await db.execute(
                    "UPDATE nominations SET description = ? WHERE id = ?",
                    (description, nomination_id)
                )
            await db.commit()

    async def toggle_nomination_status(self, nomination_id: int):
        """Переключить статус активности номинации"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                UPDATE nominations
                SET is_active = NOT is_active
                WHERE id = ?
                """,
                (nomination_id,)
            )
            await db.commit()

    async def delete_nomination(self, nomination_id: int):
        """Удалить номинацию"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "DELETE FROM nominations WHERE id = ?",
                (nomination_id,)
            )
            await db.commit()

    # ========== Методы для работы с вариантами ответов ==========

    async def create_option(self, nomination_id: int, text: str) -> int:
        """Создать вариант ответа"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """
                INSERT INTO options (nomination_id, text)
                VALUES (?, ?)
                """,
                (nomination_id, text)
            )
            await db.commit()
            return cursor.lastrowid

    async def get_options(self, nomination_id: int) -> List[Dict]:
        """Получить варианты ответов для номинации"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM options WHERE nomination_id = ? ORDER BY created_at ASC",
                (nomination_id,)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def delete_option(self, option_id: int):
        """Удалить вариант ответа"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "DELETE FROM options WHERE id = ?",
                (option_id,)
            )
            await db.commit()

    # ========== Методы для работы с голосами ==========

    async def get_user_vote(self, user_id: int, nomination_id: int) -> Optional[Dict]:
        """Получить голос пользователя в номинации"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT * FROM votes
                WHERE user_id = ? AND nomination_id = ?
                """,
                (user_id, nomination_id)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None

    async def save_vote(self, user_id: int, nomination_id: int, option_id: int):
        """Сохранить голос пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            # Проверяем, есть ли уже голос
            existing_vote = await self.get_user_vote(user_id, nomination_id)

            if existing_vote:
                # Обновляем существующий голос
                await db.execute(
                    """
                    UPDATE votes
                    SET option_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = ? AND nomination_id = ?
                    """,
                    (option_id, user_id, nomination_id)
                )
            else:
                # Создаем новый голос
                await db.execute(
                    """
                    INSERT INTO votes (user_id, nomination_id, option_id)
                    VALUES (?, ?, ?)
                    """,
                    (user_id, nomination_id, option_id)
                )
            await db.commit()

    async def can_change_vote(self, user_id: int, nomination_id: int) -> Tuple[bool, str]:
        """
        Проверить, может ли пользователь изменить свой голос
        Возвращает (True/False, сообщение)
        """
        vote = await self.get_user_vote(user_id, nomination_id)

        if not vote:
            return True, "Вы еще не голосовали в этой номинации"

        voted_at = datetime.fromisoformat(vote['voted_at'])
        days_passed = (datetime.now() - voted_at).days

        if days_passed <= VOTE_EDIT_PERIOD_DAYS:
            days_left = VOTE_EDIT_PERIOD_DAYS - days_passed
            return True, f"Вы можете изменить голос (осталось {days_left} дней)"
        else:
            return False, "Срок для изменения голоса истек (прошло более 14 дней)"

    async def get_user_votes(self, user_id: int) -> List[Dict]:
        """Получить все голоса пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """
                SELECT v.*, n.title as nomination_title, o.text as option_text
                FROM votes v
                JOIN nominations n ON v.nomination_id = n.id
                JOIN options o ON v.option_id = o.id
                WHERE v.user_id = ?
                ORDER BY v.voted_at DESC
                """,
                (user_id,)
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    # ========== Методы для статистики ==========

    async def get_nomination_stats(self, nomination_id: int) -> Dict:
        """Получить статистику по номинации"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            # Получаем все варианты ответов
            cursor = await db.execute(
                "SELECT id, text FROM options WHERE nomination_id = ?",
                (nomination_id,)
            )
            options = await cursor.fetchall()

            # Подсчитываем голоса для каждого варианта
            stats = []
            total_votes = 0

            for option in options:
                option_id = option['id']
                option_text = option['text']

                cursor = await db.execute(
                    "SELECT COUNT(*) FROM votes WHERE option_id = ?",
                    (option_id,)
                )
                count = (await cursor.fetchone())[0]
                total_votes += count

                # Получаем список проголосовавших
                cursor = await db.execute(
                    """
                    SELECT u.full_name, u.username
                    FROM votes v
                    JOIN users u ON v.user_id = u.id
                    WHERE v.option_id = ?
                    """,
                    (option_id,)
                )
                voters = await cursor.fetchall()

                stats.append({
                    'option_id': option_id,
                    'option': option_text,
                    'votes': count,
                    'voters': [dict(v) for v in voters]
                })

            # Добавляем проценты
            for stat in stats:
                if total_votes > 0:
                    stat['percentage'] = round(stat['votes'] / total_votes * 100, 1)
                else:
                    stat['percentage'] = 0

            return {
                'total_votes': total_votes,
                'options': stats
            }

    async def get_general_stats(self) -> Dict:
        """Получить общую статистику"""
        async with aiosqlite.connect(self.db_path) as db:
            # Всего пользователей
            cursor = await db.execute("SELECT COUNT(*) FROM users")
            total_users = (await cursor.fetchone())[0]

            # Одобренных пользователей
            cursor = await db.execute("SELECT COUNT(*) FROM users WHERE is_approved = TRUE")
            approved_users = (await cursor.fetchone())[0]

            # Всего номинаций
            cursor = await db.execute("SELECT COUNT(*) FROM nominations")
            total_nominations = (await cursor.fetchone())[0]

            # Активных номинаций
            cursor = await db.execute("SELECT COUNT(*) FROM nominations WHERE is_active = TRUE")
            active_nominations = (await cursor.fetchone())[0]

            # Всего голосов
            cursor = await db.execute("SELECT COUNT(*) FROM votes")
            total_votes = (await cursor.fetchone())[0]

            # Количество уникальных проголосовавших
            cursor = await db.execute("SELECT COUNT(DISTINCT user_id) FROM votes")
            voted_users = (await cursor.fetchone())[0]

            return {
                'total_users': total_users,
                'approved_users': approved_users,
                'total_nominations': total_nominations,
                'active_nominations': active_nominations,
                'total_votes': total_votes,
                'voted_users': voted_users,
                'vote_percentage': round(voted_users / approved_users * 100, 1) if approved_users > 0 else 0
            }
