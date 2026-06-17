# -*- coding: utf-8 -*-
"""
GL ingest pipeline:
  1. account_master seed (account_master_draft.csv → SQLite)
  2. gl_raw 적재 (개별 트랜잭션)
  3. gl_consol 집계 (entity + period + account_id)
"""
import sqlite3
import pandas as pd
from pathlib import Path
from gl_parser import parse_gl_file

DB_PATH          = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"
ACCOUNT_CSV      = r"C:\Users\User\Desktop\Claude\Polandupgrade\account_master_draft.csv"
LV_GL            = r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\[GL] AJ Logisvalue 2022-2026.xlsx"
ECO_GL           = r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\[GL] AJ ECO 2023-2026.xlsx"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.row_factory = sqlite3.Row
    return conn


# ── 1. account_master seed ─────────────────────────────────────────────────
def seed_account_master(conn: sqlite3.Connection, csv_path: str) -> dict[tuple, int]:
    """account_master_draft.csv → account_master. {(entity_id, source_code): account_id} 반환."""
    df = pd.read_csv(csv_path, encoding="utf-8-sig", dtype=str)

    rows_inserted = 0
    mapping: dict[tuple, int] = {}

    for _, row in df.iterrows():
        code = str(row["account_code"]).strip()
        name = str(row.get("account_name", "")).strip() if pd.notna(row.get("account_name")) else ""
        is_p = int(row.get("is_pending", 1))

        for entity in [("LVP", "in_LVP"), ("ECO", "in_ECO")]:
            eid, flag_col = entity
            if row.get(flag_col, "N") != "Y":
                continue
            try:
                cur = conn.execute(
                    "INSERT OR IGNORE INTO account_master(entity_id, source_code, source_name, kifrs_code, is_pending) "
                    "VALUES (?,?,?,?,?)",
                    (eid, code, name, None, is_p)
                )
                rows_inserted += cur.rowcount
            except sqlite3.Error as e:
                print(f"  [account_master] {eid}/{code} 오류: {e}")

            row_id = conn.execute(
                "SELECT account_id FROM account_master WHERE entity_id=? AND source_code=?",
                (eid, code)
            ).fetchone()
            if row_id:
                mapping[(eid, code)] = row_id[0]

    conn.commit()
    print(f"account_master: {rows_inserted}개 신규 삽입 | 누적 매핑 {len(mapping)}개")
    return mapping


# ── 2. gl_raw 적재 ──────────────────────────────────────────────────────────
def load_gl_raw(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    """정규화된 GL DataFrame → gl_raw INSERT OR IGNORE."""
    cols = [
        "entity_id", "journal_no", "partial_no", "journal_type",
        "posting_date", "operation_date", "document", "account_code",
        "contra_account", "amount_wn", "amount_ma", "accounting_id",
        "description", "entity_name", "amount_wn_cur", "amount_ma_cur",
        "currency", "country", "issue_date", "period",
        "source_file", "source_sheet", "source_row",
    ]
    # df에 없는 컬럼은 None으로
    for c in cols:
        if c not in df.columns:
            df[c] = None

    inserted = 0
    for _, row in df.iterrows():
        if not row.get("account_code") or not row.get("period"):
            continue
        try:
            cur = conn.execute(
                "INSERT OR IGNORE INTO gl_raw ("
                "  entity_id,journal_no,partial_no,journal_type,"
                "  posting_date,operation_date,document,account_code,"
                "  contra_account,amount_wn,amount_ma,accounting_id,"
                "  description,entity_name,amount_wn_cur,amount_ma_cur,"
                "  currency,country,issue_date,period,source_file,source_sheet,source_row"
                ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                tuple(row.get(c) for c in cols)
            )
            inserted += cur.rowcount
        except sqlite3.Error as e:
            print(f"  [gl_raw] 오류 {row.get('journal_no')}/{row.get('account_code')}: {e}")

    conn.commit()
    return inserted


# ── 3. gl_consol 집계 ──────────────────────────────────────────────────────
def rebuild_gl_consol(conn: sqlite3.Connection, account_map: dict[tuple, int]) -> None:
    """gl_raw → gl_consol 집계. INDIVIDUAL 레이어만 생성."""
    # account_map에 없는 계정은 스킵
    rows = conn.execute(
        "SELECT entity_id, period, account_code, "
        "       SUM(amount_wn) as debit, SUM(amount_ma) as credit "
        "FROM gl_raw GROUP BY entity_id, period, account_code"
    ).fetchall()

    skipped = 0
    upserted = 0
    for r in rows:
        eid, period, code, debit, credit = r
        acct_id = account_map.get((eid, code))
        if not acct_id:
            # LVP GL에는 LVP 계정, ECO GL에는 ECO 계정 매핑
            skipped += 1
            continue

        net = (debit or 0.0) - (credit or 0.0)
        # interco_flag: 계정코드 253-xx (본사 AJ NETWORKS 계정)
        interco = 1 if str(code).startswith("253") else 0

        conn.execute(
            "INSERT INTO gl_consol("
            "  entity_id, period, account_id, layer, debit, credit, amount_pln, interco_flag"
            ") VALUES (?,?,?,?,?,?,?,?)"
            "ON CONFLICT(entity_id,period,account_id,layer) DO UPDATE SET "
            "  debit=excluded.debit, credit=excluded.credit, amount_pln=excluded.amount_pln",
            (eid, period, acct_id, "INDIVIDUAL", debit or 0.0, credit or 0.0, net, interco)
        )
        upserted += 1

    conn.commit()
    print(f"gl_consol: {upserted}개 upserted | {skipped}개 account_map 미매핑 스킵")


# ── main ───────────────────────────────────────────────────────────────────
def run():
    conn = get_conn()

    print("=== [1] account_master seed ===")
    account_map = seed_account_master(conn, ACCOUNT_CSV)

    print("\n=== [2] GL 파싱 ===")
    lv_df  = parse_gl_file(LV_GL,  "LV")
    eco_df = parse_gl_file(ECO_GL, "ECO")

    # entity_id를 SQLite entity_master 키로 변환 (LV→LVP, ECO→ECO)
    lv_df["entity_id"]  = "LVP"
    eco_df["entity_id"] = "ECO"

    print("\n=== [3] gl_raw 적재 ===")
    lv_ins  = load_gl_raw(conn, lv_df)
    eco_ins = load_gl_raw(conn, eco_df)
    print(f"  LVP: {lv_ins:,}행 신규 | ECO: {eco_ins:,}행 신규")

    print("\n=== [4] gl_consol 집계 ===")
    rebuild_gl_consol(conn, account_map)

    # 검증
    total_raw = conn.execute("SELECT COUNT(*) FROM gl_raw").fetchone()[0]
    total_consol = conn.execute("SELECT COUNT(*) FROM gl_consol").fetchone()[0]
    print(f"\n검증: gl_raw {total_raw:,}행 | gl_consol {total_consol:,}행")

    conn.close()
    print("\n=== GL ingest 완료 ===")


if __name__ == "__main__":
    run()
