import os
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")
PG = os.getenv("DATABASE_URL", "postgresql://visit:demo@127.0.0.1:55432/postgres")
MONGO = os.getenv("MONGO_URL", "mongodb://127.0.0.1:57017")
SLOTS = ["09:00", "11:00", "14:00", "16:00"]
TECHS = ["Anu", "Dev", "Raj"]


def tomorrow():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)
