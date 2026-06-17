# -*- coding: utf-8 -*-
"""
아이템별 실적 취합 Excel → SQLite perf_item 적재.
대상: 로지스_해외법인_실적_아이템별_26년_취합.xlsx (취합 파일만)
시트: '2026' (row 2 = 컬럼 헤더, row 3+ = 데이터)
"""
import sqlite3
import pandas as pd
import re
from pathlib import Path

DB_PATH = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"

# 취합 파일 목록 (최신 순 - 5월이 가장 최신)
SOURCES = [
    r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\아이템별 실적\5월\[해외법인] 5월 결산 회신 요청 건\로지스_해외법인_실적_아이템별_26년_취합.xlsx",
    r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\아이템별 실적\4월\로지스_해외법인_실적_아이템별_26년_취합.xlsx",
    r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\아이템별 실적\3월\로지스_해외법인_실적_아이템별_26년_취합.xlsx",
]

# 컬럼 인덱스 (row 2 기준)
COL = {
    "month":   0,
    "entity":  1,
    "item":    2,
    "mid":     3,
    "sub":     4,
    "qty":     5,
    "area":    6,
    "util":    7,
    "rev_pl":  8,
    "rev_ac":  9,
    "achieve": 10,
    "cost":    11,
    "profit":  12,
    "note":    13,
}


def _to_float(v) -> float | None:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, str):
        v = v.strip().replace(",", "").replace(" ", "").replace("-", "")
        if not v or v == "-":
            return None
    try:
        return float(v)
    except (ValueError, TypeError):
        return None


def _to_str(v) -> str | None:
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    s = str(v).strip()
    return s if s and s.lower() != "nan" else None


def parse_takwhal(path: str | Path, year: int = 2026) -> pd.DataFrame:
    """
    취합 파일 '2026' 시트 파싱.
    Returns DataFrame with standard columns.
    """
    path = Path(path)
    try:
        df = pd.read_excel(path, sheet_name="2026", header=None, dtype=object)
    except Exception as e:
        print(f"  [ERROR] {path.name}: {e}")
        return pd.DataFrame()

    # 데이터는 row 3 이후 (row 0-2 = 헤더)
    data = df.iloc[3:].reset_index(drop=True)

    rows = []
    for _, row in data.iterrows():
        month_raw = row.iloc[COL["month"]] if len(row) > COL["month"] else None
        month = _to_float(month_raw)
        if month is None or pd.isna(month):
            continue
        try:
            month_int = int(month)
        except (ValueError, TypeError):
            continue
        if month_int < 1 or month_int > 12:
            continue

        period = f"{year}-{month_int:02d}"
        entity = _to_str(row.iloc[COL["entity"]]) or "폴란드"
        item   = _to_str(row.iloc[COL["item"]])
        mid    = _to_str(row.iloc[COL["mid"]])
        sub    = _to_str(row.iloc[COL["sub"]])

        # 완전 빈 행 스킵
        if not item and not mid and not sub:
            continue

        rows.append({
            "period":       period,
            "entity_region": entity,
            "item_cat":     item,
            "mid_cat":      mid,
            "sub_cat":      sub,
            "qty":          _to_float(row.iloc[COL["qty"]] if len(row) > COL["qty"] else None),
            "area_sqft":    _to_float(row.iloc[COL["area"]] if len(row) > COL["area"] else None),
            "utilization":  _to_float(row.iloc[COL["util"]] if len(row) > COL["util"] else None),
            "rev_plan":     _to_float(row.iloc[COL["rev_pl"]] if len(row) > COL["rev_pl"] else None),
            "rev_actual":   _to_float(row.iloc[COL["rev_ac"]] if len(row) > COL["rev_ac"] else None),
            "achieve_rate": _to_float(row.iloc[COL["achieve"]] if len(row) > COL["achieve"] else None),
            "cost_actual":  _to_float(row.iloc[COL["cost"]] if len(row) > COL["cost"] else None),
            "profit_rate":  _to_float(row.iloc[COL["profit"]] if len(row) > COL["profit"] else None),
            "note":         _to_str(row.iloc[COL["note"]] if len(row) > COL["note"] else None),
            "source_file":  path.name,
        })

    return pd.DataFrame(rows)


def load_perf_item(db_path: str = DB_PATH) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")

    total_inserted = 0
    total_ignored  = 0

    # 최신 파일부터 처리 (이미 있는 데이터는 INSERT OR IGNORE로 스킵)
    for src in SOURCES:
        p = Path(src)
        if not p.exists():
            print(f"  파일 없음: {p.name}")
            continue

        df = parse_takwhal(src)
        if df.empty:
            print(f"  데이터 없음: {p.name}")
            continue

        ins = ign = 0
        for _, row in df.iterrows():
            cur = conn.execute(
                "INSERT OR IGNORE INTO perf_item("
                "  period,entity_region,item_cat,mid_cat,sub_cat,"
                "  qty,area_sqft,utilization,rev_plan,rev_actual,"
                "  achieve_rate,cost_actual,profit_rate,note,source_file"
                ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    row["period"], row["entity_region"], row.get("item_cat"),
                    row.get("mid_cat"), row.get("sub_cat"),
                    row.get("qty"), row.get("area_sqft"), row.get("utilization"),
                    row.get("rev_plan"), row.get("rev_actual"), row.get("achieve_rate"),
                    row.get("cost_actual"), row.get("profit_rate"), row.get("note"),
                    row["source_file"],
                )
            )
            if cur.rowcount:
                ins += 1
            else:
                ign += 1

        conn.commit()
        print(f"  {p.name}: {ins}개 신규 | {ign}개 IGNORE")
        total_inserted += ins
        total_ignored  += ign

    total = conn.execute("SELECT COUNT(*) FROM perf_item").fetchone()[0]
    print(f"\n결과: perf_item 총 {total}행 (신규 {total_inserted} | IGNORE {total_ignored})")

    # 검증: 월별/entity 분포
    print("\n기간별 분포:")
    for r in conn.execute("SELECT period, entity_region, COUNT(*) cnt FROM perf_item GROUP BY period, entity_region ORDER BY period, entity_region"):
        print(f"  {r[0]} {r[1]}: {r[2]}개 아이템")

    conn.close()


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    load_perf_item()
