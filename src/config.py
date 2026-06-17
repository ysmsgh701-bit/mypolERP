# -*- coding: utf-8 -*-
"""전역 설정. 모든 모듈에서 이 파일로 경로/상수 참조."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# 경로
DATA_DIR    = Path(os.getenv("DATA_DIR",    "data"))
RAW_DIR     = Path(os.getenv("RAW_DIR",     "data/raw"))
ARCHIVE_DIR = Path(os.getenv("ARCHIVE_DIR", "data/archive"))
DB_PATH     = os.getenv("DB_PATH", str(DATA_DIR / "db" / "poland_erp.db"))
BACKUP_DIR  = Path(os.getenv("BACKUP_DIR",  ""))

# 기준일
CUTOVER_DATE = os.getenv("CUTOVER_DATE", "2026-07-01")

# 엔터티
ENTITIES = ("LVP", "ECO")

# 환율 (월별 갱신, FX 테이블 미구성 시 임시값)
FX_KRW = {
    "PLN": 417.6691,
    "EUR": 1771.6778,
    "USD": 1370.0,
    "HUF": 4.9858,
}
PLN_PER = {
    "PLN": 1.0,
    "EUR": FX_KRW["EUR"] / FX_KRW["PLN"],
    "USD": 3.96,
    "HUF": FX_KRW["HUF"] / FX_KRW["PLN"],
}

# 미결(PENDING) 플래그 — Phase 2에서 확정 전까지 건드리지 말 것
PENDING_TAX_CODES = {"298", "26", "ZAKUP"}  # 13.3% 미결
