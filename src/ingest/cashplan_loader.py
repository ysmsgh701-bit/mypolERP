# -*- coding: utf-8 -*-
"""Load 자금주보 data into fund_snapshot table."""
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from cashplan_parser import parse_all

DB = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"

FILES = {
    "LVP": r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\(AJ LogisValue Poland) 자금주보(2026_06_12) (1).xlsx",
    "ECO": r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\(AJ ECO SOLUTIONS) 자금주보(2026_06_12) (1).xlsx",
}


def _create_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS fund_snapshot (
            snap_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id     TEXT NOT NULL,
            report_date   TEXT NOT NULL,
            bank_name     TEXT NOT NULL,
            currency      TEXT NOT NULL,
            account_no    TEXT,
            balance_open  REAL,
            amount_in     REAL,
            amount_out    REAL,
            balance_close REAL,
            fx_rate       REAL,
            source_file   TEXT,
            loaded_at     TEXT DEFAULT (datetime('now')),
            UNIQUE(entity_id, report_date, bank_name, currency)
        )
    """)


def load_snapshots(conn, df):
    ins = skip = 0
    for _, r in df.iterrows():
        try:
            conn.execute("""
                INSERT OR IGNORE INTO fund_snapshot
                    (entity_id, report_date, bank_name, currency, account_no,
                     balance_open, amount_in, amount_out, balance_close, fx_rate, source_file)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, (
                r["entity_id"], r["report_date"], r["bank_name"], r["currency"],
                r["account_no"], r["balance_open"], r["amount_in"],
                r["amount_out"], r["balance_close"], r["fx_rate"], r["source_file"],
            ))
            ins += conn.execute("SELECT changes()").fetchone()[0]
        except Exception as e:
            print(f"  SKIP {r['entity_id']} {r['report_date']} {r['currency']}: {e}")
            skip += 1
    return ins, skip


def main():
    print("1. 자금주보 파싱 중 (Excel 실행)...")
    df = parse_all(FILES)
    print(f"   파싱 완료: {len(df)}행 (LVP {len(df[df.entity_id=='LVP'])}, ECO {len(df[df.entity_id=='ECO'])})")

    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA journal_mode = WAL")

    print("2. fund_snapshot 테이블 생성...")
    _create_table(conn)
    conn.commit()

    print("3. 적재 중...")
    ins, skip = load_snapshots(conn, df)
    conn.commit()
    print(f"   +{ins} inserted, {skip} skipped")

    print("\n=== fund_snapshot 요약 ===")
    for row in conn.execute("""
        SELECT entity_id, bank_name, currency,
               COUNT(*) cnt,
               MIN(report_date) earliest,
               MAX(report_date) latest,
               (SELECT balance_close FROM fund_snapshot s2
                WHERE s2.entity_id=s.entity_id AND s2.bank_name=s.bank_name
                  AND s2.currency=s.currency
                ORDER BY s2.report_date DESC LIMIT 1) latest_bal
        FROM fund_snapshot s
        GROUP BY entity_id, bank_name, currency
        ORDER BY entity_id, bank_name, currency
    """).fetchall():
        print(f"  {row[0]} | {row[1]} {row[2]}: {row[3]}건 {row[4]}~{row[5]} | 최신잔액={row[6]}")

    conn.close()


if __name__ == "__main__":
    main()
