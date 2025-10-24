# План создания Telegram бота для голосования

## Описание проекта

Telegram бот на базе aiogram для проведения голосований с системой номинаций. Бот включает роль администратора, систему заявок для новых пользователей и возможность голосования по различным номинациям.

## Основные возможности

### Для администратора:
- Просмотр и одобрение заявок от новых пользователей
- Создание, редактирование и удаление номинаций
- Добавление вариантов ответов к номинациям
- Просмотр статистики голосования в реальном времени
- Управление активными пользователями

### Для пользователей:
- Подача заявки на доступ к боту
- Голосование в доступных номинациях
- Возможность изменить свой выбор в течение 2 недель

## Технологический стек

- **Python 3.10+**
- **aiogram 3.x** - фреймворк для создания Telegram ботов
- **SQLite** - база данных для хранения информации
- **python-dotenv** - управление переменными окружения
- **aiosqlite** - асинхронная работа с SQLite

## Структура проекта

```
tg-bot/
│
├── .env                      # Переменные окружения (BOT_TOKEN, ADMIN_ID)
├── .gitignore               # Игнорируемые файлы (включая .env)
├── requirements.txt         # Зависимости проекта
├── bot.py                   # Точка входа в приложение
│
├── config/
│   └── config.py            # Конфигурация из .env
│
├── database/
│   ├── __init__.py
│   ├── database.py          # Основная логика работы с БД
│   └── models.py            # SQL-схемы таблиц
│
├── handlers/
│   ├── __init__.py
│   ├── admin.py             # Обработчики для администратора
│   ├── user.py              # Обработчики для пользователей
│   └── common.py            # Общие обработчики (/start, /help)
│
├── keyboards/
│   ├── __init__.py
│   ├── admin_kb.py          # Клавиатуры для админа
│   └── user_kb.py           # Клавиатуры для пользователей
│
├── middlewares/
│   ├── __init__.py
│   └── auth.py              # Проверка доступа пользователя
│
└── utils/
    ├── __init__.py
    └── helpers.py           # Вспомогательные функции
```

## Схема базы данных

### Таблица: users
Хранит информацию о пользователях
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER UNIQUE NOT NULL,
    username TEXT,
    full_name TEXT,
    is_approved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Таблица: access_requests
Хранит заявки на доступ к боту
```sql
CREATE TABLE access_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER NOT NULL,
    username TEXT,
    full_name TEXT,
    status TEXT DEFAULT 'pending',  -- pending, approved, rejected
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP,
    FOREIGN KEY (tg_id) REFERENCES users(tg_id)
);
```

### Таблица: nominations
Хранит номинации
```sql
CREATE TABLE nominations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Таблица: options
Хранит варианты ответов для номинаций
```sql
CREATE TABLE options (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nomination_id INTEGER NOT NULL,
    text TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (nomination_id) REFERENCES nominations(id) ON DELETE CASCADE
);
```

### Таблица: votes
Хранит голоса пользователей
```sql
CREATE TABLE votes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    nomination_id INTEGER NOT NULL,
    option_id INTEGER NOT NULL,
    voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, nomination_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (nomination_id) REFERENCES nominations(id) ON DELETE CASCADE,
    FOREIGN KEY (option_id) REFERENCES options(id) ON DELETE CASCADE
);
```

## Файл .env

```env
# Токен бота от @BotFather
BOT_TOKEN=your_bot_token_here

# Telegram ID администратора
ADMIN_ID=123456789

# Период для изменения голоса (в днях)
VOTE_EDIT_PERIOD_DAYS=14
```

## Логика работы бота

### 1. Система заявок

**Для нового пользователя:**
1. Пользователь отправляет `/start`
2. Бот проверяет, есть ли пользователь в БД
3. Если нет - создается запись в `access_requests` со статусом `pending`
4. Уведомление отправляется администратору
5. Пользователь видит сообщение: "Ваша заявка отправлена на рассмотрение"

**Для администратора:**
1. При получении новой заявки админ видит:
   - Имя пользователя
   - Username
   - Telegram ID
   - Кнопки: "Одобрить" / "Отклонить"
2. При одобрении:
   - Статус заявки меняется на `approved`
   - `users.is_approved` становится `TRUE`
   - Пользователь получает уведомление о доступе

### 2. Управление номинациями (только админ)

**Главное меню администратора:**
- Заявки (количество ожидающих)
- Номинации
- Статистика
- Пользователи

**Работа с номинациями:**
1. Создание номинации:
   - Админ вводит название номинации
   - Вводит описание (опционально)
   - Номинация сохраняется в БД

2. Добавление вариантов ответа:
   - Выбор номинации из списка
   - Добавление вариантов (можно добавить несколько)
   - Можно удалять варианты

3. Редактирование номинации:
   - Изменение названия/описания
   - Активация/деактивация номинации
   - Удаление номинации (с подтверждением)

### 3. Голосование (одобренные пользователи)

**Процесс голосования:**
1. Пользователь выбирает "Голосовать"
2. Бот показывает список активных номинаций
3. Пользователь выбирает номинацию
4. Показываются варианты ответов
5. Пользователь делает выбор
6. Голос сохраняется в БД с текущей датой

**Изменение голоса:**
- При повторном голосовании бот проверяет дату первого голоса
- Если прошло менее 14 дней - разрешает изменить
- Если прошло более 14 дней - показывает сообщение об истечении срока
- Обновляется поле `updated_at` в таблице `votes`

### 4. Статистика (только админ)

**Просмотр результатов:**
1. Выбор номинации
2. Показ результатов:
   - Каждый вариант ответа
   - Количество голосов
   - Процент от общего числа
   - Список проголосовавших пользователей

**Общая статистика:**
- Всего пользователей
- Одобренных пользователей
- Всего номинаций
- Процент проголосовавших

## Пошаговый план реализации

### Этап 1: Подготовка окружения

1. Создать виртуальное окружение:
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

2. Создать `requirements.txt`:
```
aiogram==3.4.1
aiosqlite==0.19.0
python-dotenv==1.0.0
```

3. Установить зависимости:
```bash
pip install -r requirements.txt
```

4. Создать файл `.env` с токеном бота и ID администратора

5. Создать `.gitignore`:
```
.env
venv/
__pycache__/
*.pyc
*.db
*.sqlite
.DS_Store
```

### Этап 2: Конфигурация

**Файл: config/config.py**
```python
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID'))
VOTE_EDIT_PERIOD_DAYS = int(os.getenv('VOTE_EDIT_PERIOD_DAYS', 14))

if not BOT_TOKEN or not ADMIN_ID:
    raise ValueError("BOT_TOKEN и ADMIN_ID должны быть указаны в .env файле")
```

### Этап 3: База данных

**Файл: database/database.py**

Создать класс `Database` с методами:
- `init_db()` - инициализация БД и создание таблиц
- `create_access_request()` - создание заявки
- `get_pending_requests()` - получение ожидающих заявок
- `approve_request()` - одобрение заявки
- `reject_request()` - отклонение заявки
- `is_user_approved()` - проверка статуса пользователя
- `create_nomination()` - создание номинации
- `get_nominations()` - получение списка номинаций
- `create_option()` - создание варианта ответа
- `get_options()` - получение вариантов для номинации
- `save_vote()` - сохранение голоса
- `update_vote()` - обновление голоса
- `can_change_vote()` - проверка возможности изменить голос
- `get_vote_statistics()` - получение статистики

### Этап 4: Middleware для проверки доступа

**Файл: middlewares/auth.py**

Создать middleware, который:
- Проверяет, является ли пользователь администратором
- Проверяет, одобрен ли пользователь для голосования
- Блокирует неавторизованных пользователей

### Этап 5: Клавиатуры

**Файл: keyboards/admin_kb.py**
- Главное меню администратора
- Клавиатура для работы с заявками
- Клавиатура для работы с номинациями

**Файл: keyboards/user_kb.py**
- Главное меню пользователя
- Клавиатура с номинациями
- Клавиатура с вариантами ответов

### Этап 6: Обработчики

**Файл: handlers/common.py**
- `/start` - приветствие и создание заявки
- `/help` - помощь

**Файл: handlers/admin.py**
- Просмотр заявок
- Одобрение/отклонение заявок
- Создание номинаций
- Добавление вариантов ответов
- Просмотр статистики
- Управление номинациями

**Файл: handlers/user.py**
- Просмотр номинаций
- Голосование
- Изменение голоса
- Просмотр своих голосов

### Этап 7: Главный файл

**Файл: bot.py**
```python
import asyncio
from aiogram import Bot, Dispatcher
from config.config import BOT_TOKEN
from database.database import Database
from handlers import admin, user, common
from middlewares.auth import AuthMiddleware

async def main():
    # Инициализация бота и диспетчера
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # Инициализация базы данных
    db = Database('bot.db')
    await db.init_db()

    # Регистрация middleware
    dp.message.middleware(AuthMiddleware(db))

    # Регистрация роутеров
    dp.include_router(common.router)
    dp.include_router(admin.router)
    dp.include_router(user.router)

    # Запуск бота
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())
```

## Примеры ключевых функций

### Проверка возможности изменить голос

```python
async def can_change_vote(self, user_id: int, nomination_id: int) -> tuple[bool, str]:
    """
    Проверяет, может ли пользователь изменить свой голос
    Возвращает (True/False, сообщение)
    """
    async with aiosqlite.connect(self.db_path) as db:
        cursor = await db.execute(
            """
            SELECT voted_at FROM votes
            WHERE user_id = ? AND nomination_id = ?
            """,
            (user_id, nomination_id)
        )
        result = await cursor.fetchone()

        if not result:
            return True, "Вы еще не голосовали в этой номинации"

        voted_at = datetime.fromisoformat(result[0])
        days_passed = (datetime.now() - voted_at).days

        if days_passed <= VOTE_EDIT_PERIOD_DAYS:
            days_left = VOTE_EDIT_PERIOD_DAYS - days_passed
            return True, f"Вы можете изменить голос (осталось {days_left} дней)"
        else:
            return False, "Срок для изменения голоса истек (прошло более 14 дней)"
```

### Получение статистики по номинации

```python
async def get_nomination_stats(self, nomination_id: int) -> dict:
    """
    Возвращает статистику по номинации
    """
    async with aiosqlite.connect(self.db_path) as db:
        # Получаем все варианты ответов
        cursor = await db.execute(
            """
            SELECT id, text FROM options
            WHERE nomination_id = ?
            """,
            (nomination_id,)
        )
        options = await cursor.fetchall()

        # Подсчитываем голоса для каждого варианта
        stats = []
        total_votes = 0

        for option_id, option_text in options:
            cursor = await db.execute(
                """
                SELECT COUNT(*) FROM votes
                WHERE option_id = ?
                """,
                (option_id,)
            )
            count = (await cursor.fetchone())[0]
            total_votes += count
            stats.append({
                'option': option_text,
                'votes': count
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
```

## Дополнительные улучшения (опционально)

1. **Логирование**: добавить логирование действий администратора и пользователей
2. **Уведомления**: уведомлять пользователей о новых номинациях
3. **Экспорт**: экспорт статистики в Excel/CSV
4. **Подтверждение голоса**: показывать пользователю его выбор перед сохранением
5. **Множественный выбор**: возможность выбрать несколько вариантов в одной номинации
6. **Дедлайны**: установка сроков для голосования по номинациям
7. **Анонимность**: опция скрыть список проголосовавших даже от администратора

## Безопасность

1. Не добавлять `.env` в git (добавить в `.gitignore`)
2. Не хранить токен бота в коде
3. Проверять права доступа во всех обработчиках
4. Использовать prepared statements для защиты от SQL-инъекций (aiosqlite делает это автоматически)
5. Валидировать входные данные от пользователей

## Тестирование

1. Протестировать процесс подачи заявки
2. Протестировать одобрение/отклонение заявок
3. Протестировать создание номинаций и вариантов
4. Протестировать голосование
5. Протестировать изменение голоса (в пределах 14 дней и после)
6. Протестировать статистику
7. Протестировать работу с несколькими пользователями одновременно

## Запуск бота

```bash
python bot.py
```

## Полезные команды для работы с ботом

### Команды для пользователей:
- `/start` - начало работы с ботом / подача заявки
- `/help` - справка по командам
- `/vote` - перейти к голосованию
- `/myvotes` - посмотреть свои голоса

### Команды для администратора:
- `/admin` - админ-панель
- `/requests` - список заявок
- `/nominations` - управление номинациями
- `/stats` - общая статистика
- `/users` - список пользователей

---

**Примерное время реализации:** 6-10 часов для базовой версии

**Уровень сложности:** Средний

**Требуемые знания:** Python, async/await, основы SQL, работа с aiogram
