# -*- coding: utf-8 -*-
"""Load AR/AP files into ar_master / ap_master via vendor_master seeding."""
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from ar_ap_parser import parse_ar, parse_ap

DB = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"

FILES = {
    "LVP": r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\16.06.2026_AR_AP(AJLogisValue).xlsx",
    "ECO": r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무\01062026_AR_AP(ECO).xlsx",
}


def seed_vendors(conn, customers, entity_id):
    """INSERT OR IGNORE vendors, return {name: vendor_id} map."""
    vmap = {}
    for name in customers:
        if not name or name == "nan":
            continue
        conn.execute("""
            INSERT OR IGNORE INTO vendor_master
                (entity_id, vendor_name_raw, vendor_name_std, vendor_type)
            VALUES (?, ?, ?, 'BOTH')
        """, (entity_id, name, name))
    conn.commit()
    for row in conn.execute(
        "SELECT vendor_id, vendor_name_std FROM vendor_master WHERE entity_id=?", (entity_id,)
    ).fetchall():
        vmap[row[1]] = row[0]
    return vmap


def load_ar(conn, df, vmap):
    ins = skip = 0
    for _, r in df.iterrows():
        vid = vmap.get(r["customer"])
        if vid is None:
            skip += 1
            continue
        try:
            conn.execute("""
                INSERT OR IGNORE INTO ar_master
                    (entity_id, invoice_no, vendor_id, issue_date, due_date, expected_date,
                     amount_local, currency, amount_pln, status, collected_date,
                     age_bucket, source_file)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                r["entity_id"], r["invoice_no"], vid,
                r["issue_date"], r["due_date"], r["expected_date"],
                r["amount_local"], r["currency"], r["amount_pln"],
                r["status"], r["collected_date"], r["age_bucket"], r["source_file"],
            ))
            ins += conn.execute("SELECT changes()").fetchone()[0]
        except Exception as e:
            print(f"  AR SKIP {r['invoice_no']}: {e}")
            skip += 1
    return ins, skip


def load_ap(conn, df, vmap):
    ins = skip = 0
    for _, r in df.iterrows():
        vid = vmap.get(r["customer"])
        if vid is None:
            skip += 1
            continue
        try:
            conn.execute("""
                INSERT OR IGNORE INTO ap_master
                    (entity_id, invoice_no, vendor_id, issue_date, report_month, due_date,
                     expected_date, amount_local, currency, amount_pln, status, paid_date,
                     age_bucket, source_file)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                r["entity_id"], r["invoice_no"], vid,
                r["issue_date"], r["report_month"], r["due_date"],
                r["expected_date"], r["amount_local"], r["currency"], r["amount_pln"],
                r["status"], r["paid_date"], r["age_bucket"], r["source_file"],
            ))
            ins += conn.execute("SELECT changes()").fetchone()[0]
        except Exception as e:
            print(f"  AP SKIP {r['invoice_no']}: {e}")
            skip += 1
    return ins, skip


def main():
    conn = sqlite3.connect(DB)
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("PRAGMA journal_mode = WAL")

    for entity_id, fp in FILES.items():
        print(f"\n--- {entity_id}: {fp.split(chr(92))[-1]} ---")

        df_ar = parse_ar(fp, entity_id)
        df_ap = parse_ap(fp, entity_id)
        print(f"  Parsed: AR {len(df_ar)}행, AP {len(df_ap)}행")

        all_customers = set(df_ar["customer"].dropna()) | set(df_ap["customer"].dropna())
        vmap = seed_vendors(conn, all_customers, entity_id)
        print(f"  Vendors seeded: {len(vmap)}")

        ar_ins, ar_sk = load_ar(conn, df_ar, vmap)
        ap_ins, ap_sk = load_ap(conn, df_ap, vmap)
        conn.commit()
        print(f"  AR: +{ar_ins} inserted ({ar_sk} skipped)")
        print(f"  AP: +{ap_ins} inserted ({ap_sk} skipped)")

    print("\n=== AR/AP 적재 결과 ===")
    for tbl in ["ar_master", "ap_master"]:
        cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        paid = conn.execute(f"SELECT COUNT(*) FROM {tbl} WHERE status='Y'").fetchone()[0]
        open_ = cnt - paid
        print(f"  {tbl}: {cnt}행 (완료 {paid} / 미결 {open_})")

    print("\n=== AR 미수 현황 ===")
    for r in conn.execute("""
        SELECT am.entity_id, vm.vendor_name_std,
               COUNT(*) cnt, SUM(ar.amount_pln) total_pln,
               MIN(ar.issue_date) earliest, MAX(ar.issue_date) latest
        FROM ar_master ar
        JOIN vendor_master vm ON ar.vendor_id = vm.vendor_id
        JOIN entity_master am ON ar.entity_id = am.entity_id
        WHERE ar.status='N'
        GROUP BY ar.entity_id, vm.vendor_name_std
        ORDER BY total_pln DESC
    """).fetchall():
        print(f"  {r[0]} | {r[1]}: {r[2]}건, {r[3]:,.0f} PLN ({r[4]}~{r[5]})")

    conn.close()


if __name__ == "__main__":
    main()
