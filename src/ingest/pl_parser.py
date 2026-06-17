# -*- coding: utf-8 -*-
"""Monthly P&L parser for ECO and LVP via win32com.

ECO  — Updated Internal P&L.xlsx (1 file per month, Korean mgmt format, KRW)
         Sheet = N월, Col 65 ("에코")
         R4=매출, R14=매출원가, R72=매총이익, R74=판관비, R188=영업이익, R210=순이익

LVP  — AJ LOGISVALUE POLAND P&L*.xlsm (cumulative, latest file preferred, PLN)
         Sheet = "RZiS", Cols C3-C14 = Jan-Dec
         R2=A.매출, R8=B.영업비용, R19=C.판매이익(A-B), R29=F.영업이익, R52=L.순이익

Skip rule: path containing "Accrual Miss" = broken version, skip.
"""
import os, re
import win32com.client
import pandas as pd

MONTH_PAT   = re.compile(r'(\d{1,2})월\s*재무', re.IGNORECASE)
SKIP_PATH   = ["accrual miss"]

ECO_P_ROWS = {
    "revenue":      4,
    "cogs":         14,
    "gross_profit": 72,
    "sga":          74,
    "op_income":    188,
    "net_income":   210,
}
ECO_COL = 65

LVP_RZIS_ROWS = {
    "revenue":      2,
    "cogs":         8,   # B. Operating expenses (used as cost proxy)
    "gross_profit": 19,  # C. Profit on sales (A-B)
    "sga":          None,
    "op_income":    29,  # F. Operating profit/loss
    "net_income":   52,  # L. Net profit/loss
}
LVP_COL_BASE = 3  # C3 = January, C4 = February, ...

COLS = ["entity_id", "period", "revenue", "cogs", "gross_profit",
        "sga", "op_income", "net_income", "currency", "source_file"]


def _skip_path(path):
    low = path.lower()
    return any(kw in low for kw in SKIP_PATH)


def _to_float(v):
    if v is None:
        return None
    try:
        f = float(v)
        if abs(f) > 1e12:  # formula overflow guard
            return None
        return f
    except (TypeError, ValueError):
        return None


def _find_eco_files(base_dir):
    """Yield (month_no, filepath) for each ECO Updated Internal P&L.xlsx."""
    results = {}
    for root, dirs, files in os.walk(base_dir):
        if _skip_path(root):
            continue
        m = MONTH_PAT.search(root)
        if not m:
            continue
        month_no = int(m.group(1))
        for fn in files:
            if fn == "Updated Internal P&L.xlsx":
                fp = os.path.join(root, fn)
                # prefer shorter path (less nested)
                if month_no not in results or len(fp) < len(results[month_no]):
                    results[month_no] = fp
    return sorted(results.items())


def _find_lvp_files(base_dir):
    """Yield (month_no, filepath) for each AJ LOGISVALUE POLAND P&L*.xlsm."""
    results = {}
    for root, dirs, files in os.walk(base_dir):
        if _skip_path(root):
            continue
        m = MONTH_PAT.search(root)
        if not m:
            continue
        month_no = int(m.group(1))
        for fn in files:
            if fn.startswith("AJ LOGISVALUE POLAND P&L") and fn.endswith(".xlsm"):
                fp = os.path.join(root, fn)
                if month_no not in results or len(fp) < len(results[month_no]):
                    results[month_no] = fp
    return sorted(results.items())


def _parse_eco_sheet(wb, month_no, filepath):
    target = f"{month_no}월"
    sh = None
    for i in range(1, wb.Sheets.Count + 1):
        if wb.Sheets(i).Name.strip() == target:
            sh = wb.Sheets(i)
            break
    if sh is None:
        return None
    rev = _to_float(sh.Cells(ECO_P_ROWS["revenue"], ECO_COL).Value)
    if not rev:
        return None
    return {
        "entity_id":    "ECO",
        "period":       f"2026-{month_no:02d}",
        "revenue":      rev,
        "cogs":         _to_float(sh.Cells(ECO_P_ROWS["cogs"], ECO_COL).Value),
        "gross_profit": _to_float(sh.Cells(ECO_P_ROWS["gross_profit"], ECO_COL).Value),
        "sga":          _to_float(sh.Cells(ECO_P_ROWS["sga"], ECO_COL).Value),
        "op_income":    _to_float(sh.Cells(ECO_P_ROWS["op_income"], ECO_COL).Value),
        "net_income":   _to_float(sh.Cells(ECO_P_ROWS["net_income"], ECO_COL).Value),
        "currency":     "KRW",
        "source_file":  os.path.basename(filepath),
    }


def _parse_lvp_rzis(wb, filepath):
    """Parse all months from RZiS sheet (PLN)."""
    sh = None
    for i in range(1, wb.Sheets.Count + 1):
        if wb.Sheets(i).Name.strip() == "RZiS":
            sh = wb.Sheets(i)
            break
    if sh is None:
        return []

    rows = []
    for month_offset in range(12):
        col = LVP_COL_BASE + month_offset
        month_no = month_offset + 1

        rev = _to_float(sh.Cells(LVP_RZIS_ROWS["revenue"], col).Value)
        if not rev or rev == 0:
            continue  # empty / future month

        rows.append({
            "entity_id":    "LVP",
            "period":       f"2026-{month_no:02d}",
            "revenue":      rev,
            "cogs":         _to_float(sh.Cells(LVP_RZIS_ROWS["cogs"], col).Value),
            "gross_profit": _to_float(sh.Cells(LVP_RZIS_ROWS["gross_profit"], col).Value),
            "sga":          None,
            "op_income":    _to_float(sh.Cells(LVP_RZIS_ROWS["op_income"], col).Value),
            "net_income":   _to_float(sh.Cells(LVP_RZIS_ROWS["net_income"], col).Value),
            "currency":     "PLN",
            "source_file":  os.path.basename(filepath),
        })
    return rows


def parse_pl_monthly(base_dir):
    """Scan base_dir for ECO and LVP P&L files, return combined DataFrame."""
    eco_files = _find_eco_files(base_dir)
    lvp_files = _find_lvp_files(base_dir)

    if not eco_files and not lvp_files:
        return pd.DataFrame(columns=COLS)

    xl = win32com.client.Dispatch("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False

    all_rows = []
    try:
        for month_no, fp in eco_files:
            wb = xl.Workbooks.Open(fp)
            try:
                r = _parse_eco_sheet(wb, month_no, fp)
                if r:
                    all_rows.append(r)
                    print(f"  ECO {month_no}월: 매출={r['revenue']/1e6:.0f}M | 영업이익={r['op_income']/1e6:.0f}M KRW")
            finally:
                wb.Close(False)

        for month_no, fp in lvp_files:
            wb = xl.Workbooks.Open(fp)
            try:
                rows = _parse_lvp_rzis(wb, fp)
                for r in rows:
                    all_rows.append(r)
                    print(f"  LVP {r['period']}: 매출={r['revenue']/1e3:.0f}K | 영업이익={r['op_income']/1e3:.0f}K PLN ({os.path.basename(fp)})")
            finally:
                wb.Close(False)
    finally:
        xl.Quit()

    return pd.DataFrame(all_rows, columns=COLS)
