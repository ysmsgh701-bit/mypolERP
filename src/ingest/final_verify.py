# -*- coding: utf-8 -*-
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

DB = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row

tables = [
    ("entity_master", "SELECT COUNT(*) FROM entity_master"),
    ("account_master", "SELECT COUNT(*) FROM account_master"),
    ("gl_raw", "SELECT COUNT(*) FROM gl_raw"),
    ("gl_consol", "SELECT COUNT(*) FROM gl_consol"),
    ("perf_item", "SELECT COUNT(*) FROM perf_item"),
]

print("=== DB 최종 현황 ===")
for name, q in tables:
    cnt = conn.execute(q).fetchone()[0]
    print(f"  {name:<20}: {cnt:,}행")

print("\n=== gl_raw 기간 범위 ===")
for r in conn.execute("SELECT entity_id, MIN(period), MAX(period), COUNT(*) FROM gl_raw GROUP BY entity_id"):
    print(f"  {r[0]}: {r[1]} ~ {r[2]} | {r[3]:,}행")

print("\n=== perf_item 기간 ===")
for r in conn.execute("SELECT period, entity_region, COUNT(*), SUM(rev_actual) FROM perf_item GROUP BY period, entity_region ORDER BY period"):
    rev = f"{r[3]:,.0f}" if r[3] else "N/A"
    print(f"  {r[0]} {r[1]:<6}: {r[2]}개 아이템 | 매출실적 {rev}")

print("\n=== account_master 미매핑(UNMAP) ===")
unmap = conn.execute("SELECT COUNT(*) FROM account_master WHERE kifrs_code IS NULL").fetchone()[0]
total_acct = conn.execute("SELECT COUNT(*) FROM account_master").fetchone()[0]
print(f"  K-IFRS 미매핑: {unmap}/{total_acct} ({unmap/total_acct*100:.0f}%) → Phase 2 작업 필요")

conn.close()
print("\n=== 검증 완료 ===")
