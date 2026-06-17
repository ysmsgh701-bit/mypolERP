# -*- coding: utf-8 -*-
"""Load Updated Internal P&L.xlsx data into pl_monthly table.

Usage:
  cd src/ingest && python pl_loader.py
  → scans inputs/재무/2026년 총 결산/월별/*월 재무/**/Updated Internal P&L.xlsx
  → extracts ECO col 65 for the month matching each folder
  → INSERT OR REPLACE into pl_monthly
"""
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pl_parser import parse_pl_monthly

DB       = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"
BASE_DIR = r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\2026년 총 결산\월별"


def _create_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pl_monthly (
            pl_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id    TEXT NOT NULL,
            period       TEXT NOT NULL,
            revenue      REAL,
            cogs         REAL,
            gross_profit REAL,
            sga          REAL,
            op_income    REAL,
            net_income   REAL,
            currency     TEXT NOT NULL DEFAULT 'KRW',
            source_file  TEXT,
            loaded_at    TEXT DEFAULT (datetime('now')),
            UNIQUE(entity_id, period)
        )
    """)


def main():
    print(f"1. 파싱 중 (Excel 실행)...\n   base: {BASE_DIR}")
    df = parse_pl_monthly(BASE_DIR)
    print(f"\n   파싱 완료: {len(df)}행")

    if df.empty:
        print("오류: 데이터 없음. 파일 경로를 확인하세요.")
        return

    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA journal_mode = WAL")

    print("\n2. pl_monthly 테이블 생성...")
    _create_table(conn)
    conn.commit()

    print("3. 적재 중 (INSERT OR REPLACE)...")
    ins = 0
    for _, r in df.iterrows():
        conn.execute("""
            INSERT OR REPLACE INTO pl_monthly
                (entity_id, period, revenue, cogs, gross_profit, sga, op_income, net_income, currency, source_file)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (
            r["entity_id"], r["period"], r["revenue"], r["cogs"], r["gross_profit"],
            r["sga"], r["op_income"], r["net_income"], r["currency"], r["source_file"],
        ))
        ins += 1
    conn.commit()
    print(f"   {ins}행 적재 완료")

    print("\n=== pl_monthly 요약 ===")
    for row in conn.execute("""
        SELECT entity_id, period, revenue/1e6, op_income/1e6, net_income/1e6, currency
        FROM pl_monthly
        ORDER BY entity_id, period
    """).fetchall():
        print(f"  {row[0]} {row[1]} | 매출={row[2]:.1f}M | 영업이익={row[3]:.1f}M | 순이익={row[4]:.1f}M {row[5]}")

    conn.close()


if __name__ == "__main__":
    main()
