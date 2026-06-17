# -*- coding: utf-8 -*-
"""Load bank statements into bank_txn + rebuild daily_cashflow."""
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import os, pandas as pd
from bank_parser import collect_bank_files, parse_citi, parse_pko

DB   = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"
BANK_DIR = r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\은행 내역"


def _migrate_daily_cashflow(conn):
    """Recreate daily_cashflow with currency in UNIQUE key (safe: empty table)."""
    conn.execute("DROP TABLE IF EXISTS daily_cashflow")
    conn.execute("""
        CREATE TABLE daily_cashflow (
            cf_id       INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   TEXT NOT NULL,
            cf_date     TEXT NOT NULL,
            bank_name   TEXT,
            amount_in   REAL NOT NULL DEFAULT 0,
            amount_out  REAL NOT NULL DEFAULT 0,
            balance_end REAL,
            currency    TEXT NOT NULL DEFAULT 'PLN',
            source      TEXT,
            loaded_at   TEXT DEFAULT (datetime('now')),
            UNIQUE(entity_id, cf_date, bank_name, currency)
        )
    """)


def _create_bank_txn(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bank_txn (
            txn_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            entity_id   TEXT NOT NULL,
            bank_name   TEXT NOT NULL,
            account_no  TEXT,
            txn_date    TEXT NOT NULL,
            value_date  TEXT,
            amount      REAL NOT NULL,
            currency    TEXT NOT NULL DEFAULT 'PLN',
            balance_end REAL,
            txn_type    TEXT,
            description TEXT,
            counterpart TEXT,
            source_file TEXT,
            source_row  INTEGER,
            loaded_at   TEXT DEFAULT (datetime('now')),
            UNIQUE(entity_id, bank_name, source_file, source_row)
        )
    """)


def load_bank_txn(conn, df):
    inserted = 0
    skipped = 0
    for _, row in df.iterrows():
        if not row["txn_date"]:
            skipped += 1
            continue
        try:
            conn.execute("""
                INSERT OR IGNORE INTO bank_txn
                (entity_id, bank_name, account_no, txn_date, value_date,
                 amount, currency, balance_end, txn_type, description,
                 counterpart, source_file, source_row)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                row["entity_id"], row["bank_name"], row["account_no"],
                row["txn_date"], row["value_date"],
                row["amount"], row["currency"], row["balance_end"],
                row["txn_type"], row["description"], row["counterpart"],
                row["source_file"], int(row["source_row"]),
            ))
            inserted += conn.execute("SELECT changes()").fetchone()[0]
        except Exception as e:
            skipped += 1
            print(f"  SKIP row {row['source_row']}: {e}")
    return inserted, skipped


def rebuild_daily_cashflow(conn):
    conn.execute("DELETE FROM daily_cashflow")
    conn.execute("""
        INSERT INTO daily_cashflow
            (entity_id, cf_date, bank_name, amount_in, amount_out,
             balance_end, currency, source)
        SELECT
            entity_id,
            txn_date,
            bank_name,
            SUM(CASE WHEN amount > 0 THEN amount ELSE 0 END),
            SUM(CASE WHEN amount < 0 THEN -amount ELSE 0 END),
            MAX(balance_end),
            currency,
            'BANK_STMT'
        FROM bank_txn
        GROUP BY entity_id, txn_date, bank_name, currency
    """)
    cnt = conn.execute("SELECT COUNT(*) FROM daily_cashflow").fetchone()[0]
    return cnt


def main():
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("PRAGMA journal_mode = WAL")

    print("1. Migrating daily_cashflow schema...")
    _migrate_daily_cashflow(conn)

    print("2. Creating bank_txn table...")
    _create_bank_txn(conn)
    conn.commit()

    print("3. Discovering bank files...")
    bank_files = collect_bank_files(BANK_DIR)
    print(f"   Found {len(bank_files)} files")

    total_ins = 0
    total_skip = 0
    for btype, fp in bank_files:
        fname = os.path.basename(fp)
        try:
            if btype == "CITI":
                df = parse_citi(fp)
            else:
                df = parse_pko(fp)

            ins, sk = load_bank_txn(conn, df)
            total_ins += ins
            total_skip += sk
            print(f"   {btype} {fname}: +{ins} inserted, {sk} skipped")
        except Exception as e:
            print(f"   ERROR {fname}: {e}")

    conn.commit()

    print(f"\n4. bank_txn total: {total_ins} rows inserted ({total_skip} skipped)")

    print("5. Rebuilding daily_cashflow...")
    cf_cnt = rebuild_daily_cashflow(conn)
    conn.commit()
    print(f"   daily_cashflow: {cf_cnt} rows")

    print("\n=== Bank ingest complete ===")
    for row in conn.execute("""
        SELECT entity_id, bank_name, currency, COUNT(*), MIN(txn_date), MAX(txn_date)
        FROM bank_txn
        GROUP BY entity_id, bank_name, currency
        ORDER BY bank_name, currency
    """).fetchall():
        print(f"  {row[0]} | {row[1]} {row[2]}: {row[3]:,}건 {row[4]}~{row[5]}")

    conn.close()


if __name__ == "__main__":
    main()
