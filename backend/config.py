import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

BACKEND = Path(__file__).resolve().parent
ROOT = BACKEND.parent
SQL = BACKEND / "sql"
EVIDENCE = ROOT / "evidence"
load_dotenv(ROOT / ".env")
PG = os.getenv("DATABASE_URL", "postgresql://visit:demo@127.0.0.1:55432/postgres")
MONGO = os.getenv("MONGO_URL", "mongodb://127.0.0.1:57017")
SLOTS = ["09:00", "11:00", "14:00", "16:00"]
TECHS = ["Anu", "Dev", "Raj"]


def tomorrow():
    return datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)


def evidence_files():
    """The website and standalone replay show the same source files."""
    files = [
        SQL / "schema.sql",
        SQL / "schedule.sql",
        ROOT / "samples.jsonl",
        BACKEND / "faq.json",
        ROOT / "results.md",
        EVIDENCE / "mongo.json",
        EVIDENCE / "links.json",
    ]
    return {path.name: path.read_text(encoding="utf8") for path in files if path.exists()}
