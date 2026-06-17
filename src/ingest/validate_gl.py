# -*- coding: utf-8 -*-
"""GL ingest 결과 검증."""
import sys, io, sqlite3
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

DB = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row

print("=== gl_raw 현황 ===")
for r in conn.execute("SELECT entity_id, COUNT(*) cnt, MIN(period) min_p, MAX(period) max_p FROM gl_raw GROUP BY entity_id"):
    print(f"  {r['entity_id']}: {r['cnt']:,}행 | {r['min_p']} ~ {r['max_p']}")

print("\n=== gl_raw 월별 행수 (상위 10) ===")
for r in conn.execute("SELECT entity_id, period, COUNT(*) cnt FROM gl_raw GROUP BY entity_id, period ORDER BY entity_id, period DESC LIMIT 20"):
    print(f"  {r['entity_id']} {r['period']}: {r['cnt']:,}행")

print("\n=== gl_consol 월별 (entity, 상위 5) ===")
for r in conn.execute("SELECT entity_id, COUNT(*) cnt FROM gl_consol GROUP BY entity_id"):
    print(f"  {r['entity_id']}: {r['cnt']:,}집계행")

print("\n=== 중복 가능성 확인 ===")
# journal_no + partial_no가 같은데 posting_date가 다른 경우
dup_rows = conn.execute("""
    SELECT entity_id, journal_no, partial_no, account_code,
           COUNT(DISTINCT posting_date) date_cnt, COUNT(*) total
    FROM gl_raw
    GROUP BY entity_id, journal_no, partial_no, account_code
    HAVING COUNT(*) > 1
    LIMIT 5
""").fetchall()
if dup_rows:
    print("  동일 journal+partial+account에 여러 posting_date:")
    for r in dup_rows:
        print(f"    {r['entity_id']} jno={r['journal_no']} acc={r['account_code']}: {r['total']}건, {r['date_cnt']}개 날짜")
else:
    print("  중복 없음")

print("\n=== INSERT IGNORE로 스킵된 원인 분석 ===")
# 원본 파일 행수 vs DB 행수 비교
import pandas as pd
BASE = r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무"
xl_lv = pd.ExcelFile(f"{BASE}/[GL] AJ Logisvalue 2022-2026.xlsx")
xl_eco = pd.ExcelFile(f"{BASE}/[GL] AJ ECO 2023-2026.xlsx")

lv_total = sum(len(pd.read_excel(f"{BASE}/[GL] AJ Logisvalue 2022-2026.xlsx", sheet_name=s, dtype=str)) for s in xl_lv.sheet_names)
eco_total = sum(len(pd.read_excel(f"{BASE}/[GL] AJ ECO 2023-2026.xlsx", sheet_name=s, dtype=str)) for s in xl_eco.sheet_names)

db_lv = conn.execute("SELECT COUNT(*) FROM gl_raw WHERE entity_id='LVP'").fetchone()[0]
db_eco = conn.execute("SELECT COUNT(*) FROM gl_raw WHERE entity_id='ECO'").fetchone()[0]

print(f"  LV  원본 {lv_total:,}행 → DB {db_lv:,}행 (스킵 {lv_total-db_lv:,}개)")
print(f"  ECO 원본 {eco_total:,}행 → DB {db_eco:,}행 (스킵 {eco_total-db_eco:,}개)")

# 시트별 분포 확인 - 연도 중복 여부
print("\n  시트별 행수 (LV):")
for s in xl_lv.sheet_names:
    n = len(pd.read_excel(f"{BASE}/[GL] AJ Logisvalue 2022-2026.xlsx", sheet_name=s, dtype=str))
    print(f"    {s}: {n:,}행")

conn.close()
