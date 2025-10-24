import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID'))
VOTE_EDIT_PERIOD_DAYS = int(os.getenv('VOTE_EDIT_PERIOD_DAYS', 14))

if not BOT_TOKEN or not ADMIN_ID:
    raise ValueError("BOT_TOKEN и ADMIN_ID должны быть указаны в .env файле")
