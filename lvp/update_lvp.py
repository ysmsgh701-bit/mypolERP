# -*- coding: utf-8 -*-
"""
LVP_Cash_Forecast_v4 업데이트  (LVP 전용본 2026-06-17)
 - AR_원장: 완료Y/N 업데이트 + 누락 인보이스 추가 (멱등)
 - AP_원장: 회계법인 기준 전체 교체 (타임스탬프 백업 보존)

이 파일은 LogisValue(LVP) 전용. ECO는 합치지 않는다(ECO는 별도 파일로).
재검토 반영: B1/M1/M2/M3 + [신규] ECO 병합 제거 → AR invoice 키 충돌(14건) 및 entity 혼입 제거.
"""
import pandas as pd
import xlwings as xw
from openpyxl import load_workbook as _lw
import os, re
import numpy as np
from datetime import datetime

BASE     = r"C:\Users\User\Desktop\Claude\Polandupgrade"
LVP_PATH = os.path.join(BASE, "LVP_Cash_Forecast_v4.xlsx")
LV_PATH  = os.path.join(BASE, "16.06.2026_AR_AP(AJLogisValue).xlsx")
# ECO_PATH 제거 — 이 스크립트는 LVP 전용

# 환율 — PLN_PER 단일 소스, FX_KRW 유도 (M2)
KRW_PER_PLN = 417.6691
PLN_PER = {"PLN": 1.0, "EUR": 1771.6778/417.6691, "USD": 3.96, "HUF": 4.9858/417.6691}

_usd_default = round(PLN_PER["USD"] * KRW_PER_PLN)
_inp = input(f"USD→KRW 환율 입력 (기본 {_usd_default:,.0f}원, Enter=유지): ").strip()
if _inp:
    PLN_PER["USD"] = float(_inp) / KRW_PER_PLN

FX_KRW = {c: p * KRW_PER_PLN for c, p in PLN_PER.items()}
print(f"  적용 환율: USD→KRW {FX_KRW['USD']:,.0f}  PLN→KRW {KRW_PER_PLN:,.4f}")

# ── helpers ──────────────────────────────────────────────────
def safe_date(v):
    if v is None:
        return None
    try:
        d = pd.to_datetime(str(v), errors="coerce")
        return None if pd.isna(d) else d.to_pydatetime().replace(tzinfo=None)
    except:
        return None

def parse_paid(v):
    """'paid DD.MM.YYYY' → datetime, else None"""
    s = str(v) if v else ""
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", s)
    if m and "paid" in s.lower():
        try:
            return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except:
            pass
    return None

def sfloat(v, d=0.0):
    try:
        f = float(v)
        return d if (np.isnan(f) or np.isinf(f)) else f
    except:
        return d

def yn(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "N"
    return "Y" if str(v).strip().upper() in {"Y","O","완료","TRUE","1"} else "N"

def lv_ap_currency_map(path, sheet="AP", inv_col=4, amt_col=8, start_row=6):
    """LV AP 통화 판정 — 금액 셀 number_format의 [$USD]/[$PLN] 접두어 사용 (M1)."""
    wb = _lw(path, data_only=True)
    ws = wb[sheet]
    cmap = {}
    for r in range(start_row, ws.max_row + 1):
        inv = ws.cell(row=r, column=inv_col).value
        if inv is None or str(inv).strip() == "":
            continue
        fmt = ws.cell(row=r, column=amt_col).number_format or ""
        mt = re.search(r"\[\$([A-Za-z]{3})\]", fmt)
        cmap[str(inv).strip()] = mt.group(1).upper() if mt else "PLN"
    wb.close()
    return cmap

def cur_amt(row, src):
    """(currency, amount) — LV AR 전용(별도 USD/EUR/PLN 컬럼)."""
    usd_i = {"lv_ar": 8}[src]
    eur_i = {"lv_ar": 9}[src]
    pln_i = {"lv_ar": 10}[src]
    usd, eur, pln = sfloat(row.iloc[usd_i]), sfloat(row.iloc[eur_i]), sfloat(row.iloc[pln_i])
    if usd > 0: return "USD", usd
    if eur > 0: return "EUR", eur
    return "PLN", pln

# ── read LVP live (M3 — openpyxl, read-only) ─────────────────
def _live_ar(path, sheet="AR_원장(매출)"):
    wb = _lw(path, data_only=True, read_only=True)
    ws = wb[sheet]
    inv_map, max_no, last_row = {}, 0, 4
    for row in ws.iter_rows(min_row=5):
        no_v = row[0].value
        if no_v is None:
            continue
        try:
            no = int(float(no_v))
        except (TypeError, ValueError):
            continue
        inv  = str(row[1].value).strip() if row[1].value else ""
        yn_v = str(row[12].value).strip() if row[12].value else "N"
        inv_map[inv] = (row[0].row, yn_v)
        max_no   = max(max_no, no)
        last_row = row[0].row
    wb.close()
    return inv_map, max_no, last_row

def _live_ap_last_row(path, sheet="AP_원장(매입)"):
    wb = _lw(path, data_only=True, read_only=True)
    ws = wb[sheet]
    last = 4
    for row in ws.iter_rows(min_row=5):
        if row[0].value is not None:
            last = row[0].row
    wb.close()
    return last

# ── read source files (LVP only) ─────────────────────────────
print("Reading LV source file...")
lv_ar = pd.read_excel(LV_PATH, sheet_name="AR", header=4)
lv_ap = pd.read_excel(LV_PATH, sheet_name="AP", header=4)
lv_ar = lv_ar[lv_ar.iloc[:, 2].notna()].copy()   # Invoice No at iloc[2]
lv_ap = lv_ap[lv_ap.iloc[:, 3].notna()].copy()   # Invoice No at iloc[3]
print(f"  LV AR {len(lv_ar)} rows  LV AP {len(lv_ap)} rows")

lv_ap_cur = lv_ap_currency_map(LV_PATH)           # M1
usd_count = sum(1 for c in lv_ap_cur.values() if c != "PLN")
print(f"  LV AP currency map: {len(lv_ap_cur)} entries, non-PLN={usd_count}")

print("Reading LVP live state...")
lvp_inv, live_ar_max_no, live_ar_last_row = _live_ar(LVP_PATH)
live_ap_last_row = _live_ap_last_row(LVP_PATH)
print(f"  LVP AR {len(lvp_inv)} invoices (max No={live_ar_max_no}, last row={live_ar_last_row})")
print(f"  LVP AP last data row={live_ap_last_row}")

# ── build AR source map (LV AR only) ─────────────────────────
src_map = {}
for _, row in lv_ar.iterrows():
    inv  = str(row.iloc[2]).strip()
    paid = parse_paid(row.iloc[14])
    due  = paid or safe_date(row.iloc[14])
    c, a = cur_amt(row, "lv_ar")
    pln  = a * PLN_PER.get(c, 1.0)
    src_map[inv] = {
        "yn":       "Y" if paid else yn(row.iloc[17]),
        "customer": str(row.iloc[3]).strip(),
        "due":      due,
        "issue":    safe_date(row.iloc[1]),
        "cur": c, "orig": a, "pln": pln,
        "krw":      pln * KRW_PER_PLN,
        "overdue":  0 if paid else int(sfloat(row.iloc[15])),
        "src":      "LV_AR",
    }
print(f"\nAR source map: {len(src_map)} invoices")

# ── cross-reference (vs live LVP AR) ─────────────────────────
updates, new_invs = [], []
for inv, s in src_map.items():
    if inv in lvp_inv:
        erow, old_yn = lvp_inv[inv]
        if old_yn != s["yn"]:
            updates.append((erow, s["yn"], inv, old_yn))
    else:
        new_invs.append(inv)
print(f"AR matches: {len(src_map)-len(new_invs)}, status changes: {len(updates)}, new: {len(new_invs)}")

# ── build new AR rows ────────────────────────────────────────
next_no = live_ar_max_no + 1
new_ar_data = []
for inv in new_invs:
    s     = src_map[inv]
    month = s["issue"].strftime("%Y-%m") if s["issue"] else ""
    new_ar_data.append([
        next_no, inv, s["customer"], s["due"], s["due"],
        s["cur"], s["orig"], s["issue"], month,
        FX_KRW.get(s["cur"], KRW_PER_PLN), s["pln"], s["krw"],
        s["yn"], s["overdue"],
    ])
    next_no += 1

# ── build new AP rows (LV AP only) ───────────────────────────
new_ap_data = []
def make_ap_row(inv, customer, due, issue, cur, orig, status_yn, overdue):
    pln = orig * PLN_PER.get(cur, 1.0)
    krw = pln * KRW_PER_PLN
    month = issue.strftime("%Y-%m") if issue else ""
    return [None, inv, customer, due, due, cur, orig, issue, month,
            FX_KRW.get(cur, KRW_PER_PLN), pln, krw, status_yn, overdue]

# LV AP: inv=iloc[3], customer=iloc[4], amt=iloc[7], deadline=iloc[9], overdue=iloc[10]
# 13열(0~12)뿐 — Payment Status 컬럼 없음 → paid 텍스트 없으면 미납("N") (B1). 통화는 lv_ap_cur (M1)
for _, row in lv_ap.iterrows():
    inv      = str(row.iloc[3]).strip()
    customer = str(row.iloc[4]).strip() if row.iloc[4] and str(row.iloc[4]) != "nan" else ""
    paid     = parse_paid(row.iloc[9])
    due      = paid or safe_date(row.iloc[9])
    overdue  = 0 if paid else int(sfloat(row.iloc[10]))
    status   = "Y" if paid else "N"
    issue    = safe_date(row.iloc[1])
    cur      = lv_ap_cur.get(inv, "PLN")
    orig     = sfloat(row.iloc[7])
    new_ap_data.append(make_ap_row(inv, customer, due, issue, cur, orig, status, overdue))

new_ap_data.sort(key=lambda r: (r[7] or datetime.min, r[1]))
for i, r in enumerate(new_ap_data):
    r[0] = i + 1
print(f"\nNew AP rows: {len(new_ap_data)} (replacing rows 5-{live_ap_last_row})")

# ── apply via xlwings ────────────────────────────────────────
print("\nOpening LVP file via xlwings...")
app = xw.App(visible=False)
try:
    wb = app.books.open(LVP_PATH)

    ar_ws = wb.sheets["AR_원장(매출)"]
    for (erow, new_yn, inv, old_yn) in updates:
        ar_ws.cells(erow, 13).value = new_yn
        print(f"  AR update row{erow}: {inv} {old_yn}→{new_yn}")
    if new_ar_data:
        for i, row_data in enumerate(new_ar_data):
            erow = live_ar_last_row + i + 1
            for col, val in enumerate(row_data, start=1):
                ar_ws.cells(erow, col).value = val
            print(f"  AR new row{erow}: {row_data[1]} | {row_data[2]} | Y/N={row_data[12]}")

    ap_ws = wb.sheets["AP_원장(매입)"]
    backup_name = "AP_백업_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    ap_ws.copy(after=ap_ws, name=backup_name)
    print(f"\nAP backup sheet '{backup_name}' created")
    if live_ap_last_row >= 5:
        ap_ws.range(f"A5:N{live_ap_last_row}").clear_contents()
    print(f"  Cleared AP rows 5-{live_ap_last_row}")
    for i, row_data in enumerate(new_ap_data):
        erow = 5 + i
        for col, val in enumerate(row_data, start=1):
            ap_ws.cells(erow, col).value = val
    print(f"  Written {len(new_ap_data)} AP rows")

    wb.save()
    wb.close()
    print("\nSaved successfully.")
finally:
    app.quit()

print("\n=== DONE (LVP only) ===")
print(f"AR: {len(updates)} status updates, {len(new_ar_data)} new rows")
print(f"AP: rows 5-{live_ap_last_row} replaced → {len(new_ap_data)} rows")
