# -*- coding: utf-8 -*-
"""Load plan P&L, item variance, and SGA variance into SQLite.

Usage:
  cd src/ingest && python variance_loader.py

Tables created/updated:
  pl_plan       — monthly P&L plan (LVP + ECO, PLN)
  item_variance — item-level plan vs actual (폴란드/에코 rows)
  sga_variance  —판관비 MoM 증감사유 (5월 기준)
"""
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from variance_parser import parse_all

DB = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"


def _create_tables(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pl_plan (
            plan_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id    TEXT NOT NULL,
            period       TEXT NOT NULL,
            revenue      REAL,
            cogs         REAL,
            gross_profit REAL,
            sga          REAL,
            op_income    REAL,
            currency     TEXT NOT NULL DEFAULT 'PLN',
            source_file  TEXT,
            loaded_at    TEXT DEFAULT (datetime('now')),
            UNIQUE(entity_id, period)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS item_variance (
            iv_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id     TEXT NOT NULL,
            period        TEXT NOT NULL,
            item_type     TEXT,
            item_category TEXT,
            item_name     TEXT,
            qty           REAL,
            plan_rev      REAL,
            actual_rev    REAL,
            achieve_rate  REAL,
            plan_cogs     REAL,
            actual_cogs   REAL,
            currency      TEXT NOT NULL DEFAULT 'PLN',
            source_file   TEXT,
            loaded_at     TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sga_variance (
            sv_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id    TEXT NOT NULL,
            period       TEXT NOT NULL,
            item         TEXT,
            prev_amt     REAL,
            curr_amt     REAL,
            delta_amt    REAL,
            delta_pct    REAL,
            reason       TEXT,
            currency     TEXT NOT NULL DEFAULT 'PLN',
            source_file  TEXT,
            loaded_at    TEXT DEFAULT (datetime('now'))
        )
    """)


def main():
    print("1. 파싱 중 (Excel 실행)...")
    df_plan, df_items, df_sga = parse_all()
    print(f"   pl_plan {len(df_plan)}행 | item_variance {len(df_items)}행 | sga_variance {len(df_sga)}행")

    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA journal_mode = WAL")
    _create_tables(conn)
    conn.commit()

    # pl_plan
    print("2. pl_plan 적재...")
    for _, r in df_plan.iterrows():
        conn.execute("""
            INSERT OR REPLACE INTO pl_plan
                (entity_id, period, revenue, cogs, gross_profit, sga, op_income, currency, source_file)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (r["entity_id"], r["period"], r["revenue"], r["cogs"],
              r["gross_profit"], r["sga"], r["op_income"], r["currency"], r["source_file"]))

    # item_variance — clear existing and reload
    print("3. item_variance 적재...")
    conn.execute("DELETE FROM item_variance")
    for _, r in df_items.iterrows():
        conn.execute("""
            INSERT INTO item_variance
                (entity_id, period, item_type, item_category, item_name, qty,
                 plan_rev, actual_rev, achieve_rate, plan_cogs, actual_cogs, currency, source_file)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (r["entity_id"], r["period"], r["item_type"], r["item_category"],
              r["item_name"], r["qty"], r["plan_rev"], r["actual_rev"],
              r["achieve_rate"], r["plan_cogs"], r["actual_cogs"],
              r["currency"], r["source_file"]))

    # sga_variance — clear and reload
    print("4. sga_variance 적재...")
    conn.execute("DELETE FROM sga_variance")
    for _, r in df_sga.iterrows():
        conn.execute("""
            INSERT INTO sga_variance
                (entity_id, period, item, prev_amt, curr_amt, delta_amt, delta_pct, reason, currency, source_file)
            VALUES (?,?,?,?,?,?,?,?,?,?)
        """, (r["entity_id"], r["period"], r["item"], r["prev_amt"], r["curr_amt"],
              r["delta_amt"], r["delta_pct"], r["reason"], r["currency"], r["source_file"]))

    conn.commit()

    # Summary
    print("\n=== pl_plan 요약 ===")
    for row in conn.execute("""
        SELECT entity_id, period,
               revenue/1e3, op_income/1e3
        FROM pl_plan ORDER BY entity_id, period
    """).fetchall():
        print(f"  {row[0]} {row[1]} | 매출 계획={row[2]:.0f}K | 영업이익 계획={row[3]:.0f}K PLN")

    print("\n=== item_variance 월별 합계 ===")
    for row in conn.execute("""
        SELECT entity_id, period,
               SUM(COALESCE(plan_rev,0)), SUM(COALESCE(actual_rev,0)), COUNT(*)
        FROM item_variance
        GROUP BY entity_id, period
        ORDER BY entity_id, period
    """).fetchall():
        ach = row[3]/row[2] if row[2] else 0
        print(f"  {row[0]} {row[1]} | 계획={row[2]/1e3:.0f}K 실적={row[3]/1e3:.0f}K 달성={ach:.0%} ({row[4]}행)")

    conn.close()
    print("\n완료.")


if __name__ == "__main__":
    main()
