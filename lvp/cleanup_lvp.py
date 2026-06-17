# -*- coding: utf-8 -*-
"""
LVP_Cash_Forecast_v4 정리 스크립트 (2026-06-17, xlwings 전용)
목적: 'LVP 전용' 원칙에 맞게 AR_원장(매출)/AP_원장(매입)에서
      ① ECO 유입 행 제거  ② (invoice,customer) 중복 행 제거  ③ No 재번호.

[중요] LVP_Cash_Forecast_v4.xlsx 는 확장자만 .xlsx 이고 실제로는 .xls(OLE2) 바이너리다.
  → openpyxl 로는 못 연다(BadZipFile). 그래서 LVP 는 xlwings(Excel COM)로만 다룬다.
  → 같은 이유로 update_lvp.py 의 _live_ar(openpyxl) 도 이 파일에선 실패한다.
     권장: Excel에서 '다른 이름으로 저장 → Excel 통합 문서(.xlsx)'로 진짜 xlsx 변환.

안전장치:
  - DRY_RUN=True  : 제거 대상만 출력, 파일 변경 없음(기본).
  - DRY_RUN=False : 적용. AR/AP 원장을 타임스탬프 백업 시트로 복사 후 행 삭제.

ECO 식별: ECO 소스(01062026_AR_AP(ECO).xlsx)의 (invoice, customer) 쌍과 일치하는 행.
  (invoice 14건이 LV과 충돌하나 병합 시 ECO customer가 기록됐으므로 쌍으로 정확 분리)
주의: 충돌 14건의 LV 원본은 병합 때 덮여 사라짐 → 정리 후 LVP 전용 update 재실행 시 복원됨.
"""
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import os, shutil
from datetime import datetime
from openpyxl import load_workbook as _lw   # ECO 소스(정상 xlsx) 전용
import xlwings as xw

BASE = r"C:\Users\User\Desktop\Claude\Polandupgrade"
LVP  = os.path.join(BASE, "LVP_Cash_Forecast_v4.xlsx")
ECO  = os.path.join(BASE, "01062026_AR_AP(ECO).xlsx")

DRY_RUN = True        # ← 검토 후 실제 적용하려면 False
SAVE_AS_XLSX = True   # 적용 시 진짜 .xlsx(OpenXML)로 저장 → openpyxl 기반 코드 정상화. 원본 .xls는 파일백업.
XL_OPENXML = 51       # Excel FileFormat: xlOpenXMLWorkbook(.xlsx)

AR_SHEET = "AR_원장(매출)"
AP_SHEET = "AP_원장(매입)"
COL_NO, COL_INV, COL_CUST, COL_PLN = 1, 2, 3, 11   # 원장 컬럼(1-based)

def norm(v):
    return str(v).strip().lower() if v is not None else ""

# ── ECO 소스 (invoice, customer) 키 (openpyxl, 정상 xlsx) ────
def eco_source_keys(path):
    wb = _lw(path, data_only=True)
    pairs = set()
    for sheet, inv_col, cust_col in [("AR", 4, 5), ("AP", 4, 5)]:  # ECO inv=col4(D), customer=col5(E)
        ws = wb[sheet]
        for r in range(6, ws.max_row + 1):
            inv = ws.cell(row=r, column=inv_col).value
            if inv is None or str(inv).strip() == "":
                continue
            pairs.add((norm(inv), norm(ws.cell(row=r, column=cust_col).value)))
    wb.close()
    return pairs

# ── 원장 읽기 (xlwings) ──────────────────────────────────────
def last_data_row(ws):
    if ws.range((5, COL_NO)).value is None:
        return 4
    return ws.range((4, COL_NO)).end("down").row

def read_ledger(ws):
    last = last_data_row(ws)
    rows = []
    if last < 5:
        return rows
    block = ws.range((5, 1), (last, COL_PLN)).value
    if last == 5:
        block = [block]   # 단일 행이면 중첩 아님
    for i, vals in enumerate(block):
        no = vals[COL_NO - 1]
        inv = vals[COL_INV - 1]
        if no is None or inv is None or str(inv).strip() == "":
            continue
        cust = vals[COL_CUST - 1]
        rows.append((5 + i, str(inv).strip(), str(cust).strip() if cust else "", vals[COL_PLN - 1]))
    return rows

def plan(rows, eco_pairs):
    remove, seen = [], set()
    for er, inv, cust, pln in rows:
        key = (norm(inv), norm(cust))
        if key in eco_pairs:
            remove.append((er, inv, cust, pln, "ECO유입"))
        elif key in seen:
            remove.append((er, inv, cust, pln, "중복"))
        else:
            seen.add(key)
    return remove

def report(sheet, rows, remove):
    eco_n = sum(1 for x in remove if x[4] == "ECO유입")
    dup_n = sum(1 for x in remove if x[4] == "중복")
    print(f"[{sheet}] 데이터 {len(rows)}행 -> 제거 {len(remove)}행 (ECO유입 {eco_n}, 중복 {dup_n}), 잔존 {len(rows)-len(remove)}행")
    for er, inv, cust, pln, reason in remove:
        plns = f"{pln:,.0f}" if isinstance(pln, (int, float)) else str(pln)
        print(f"    - R{er} [{reason}] {inv} | {cust} | PLN {plns}")
    print()

# ── 실행 ─────────────────────────────────────────────────────
eco_pairs = eco_source_keys(ECO)
print(f"ECO 소스 (invoice,customer) 키: {len(eco_pairs)}개\n")

ts = datetime.now().strftime("%Y%m%d_%H%M%S")
# 적용 시: 원본(.xls 내용) 파일 자체를 먼저 백업 (포맷 변환 전 보존)
if not DRY_RUN:
    bak = os.path.join(BASE, f"LVP_Cash_Forecast_v4_원본백업_{ts}.xls")
    shutil.copy2(LVP, bak)
    print(f"원본 파일 백업: {os.path.basename(bak)}\n")

app = xw.App(visible=False)
app.display_alerts = False
try:
    wb = app.books.open(LVP, read_only=DRY_RUN)
    print("=== DRY-RUN (변경 없음) ===\n" if DRY_RUN else "=== 실제 적용 ===\n")
    for sheet, tag in [(AR_SHEET, "AR원장"), (AP_SHEET, "AP원장")]:
        ws = wb.sheets[sheet]
        rows = read_ledger(ws)
        remove = plan(rows, eco_pairs)
        report(sheet, rows, remove)
        if not DRY_RUN and remove:
            ws.copy(after=ws, name=f"{tag}_정리전_{ts}")              # 백업
            for er in sorted([x[0] for x in remove], reverse=True):   # 아래→위 삭제
                ws.range(f"{er}:{er}").delete()
            kept = len(rows) - len(remove)
            for i in range(kept):                                     # No 재번호
                ws.cells(5 + i, COL_NO).value = i + 1
            print(f"    -> {sheet}: {len(remove)}행 삭제, No 1~{kept} 재번호\n")
    if not DRY_RUN:
        if SAVE_AS_XLSX:
            wb.api.SaveAs(LVP, FileFormat=XL_OPENXML)   # 진짜 .xlsx(OpenXML)로 저장
            print("저장 완료(진짜 .xlsx로 변환). 이제 openpyxl 기반 update_lvp도 정상 동작.")
        else:
            wb.save()
            print("저장 완료(.xls 포맷 유지).")
        print("이후 LVP 전용 update 재실행 권장(충돌 14건 LV 원본 복원).")
    else:
        print("검토 후 실제 적용: 상단 DRY_RUN=False 로 변경하고 재실행.")
    wb.close()
finally:
    app.quit()
