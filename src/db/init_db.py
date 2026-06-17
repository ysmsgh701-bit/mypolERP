# -*- coding: utf-8 -*-
"""SQLite 데이터베이스 초기화. 최초 1회 실행."""
import sqlite3
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "data/db/poland_erp.db")
SCHEMA  = Path(__file__).parent / "schema.sql"


def init_db(db_path: str = DB_PATH) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")  # 동시 읽기 허용
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    conn.commit()
    conn.close()
    print(f"DB initialized: {db_path}")


if __name__ == "__main__":
    init_db()
