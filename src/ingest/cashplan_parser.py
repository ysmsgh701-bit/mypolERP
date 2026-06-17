# -*- coding: utf-8 -*-
"""자금주보 Excel parser via win32com (OLE2 .xlsx-named .xls files)."""
import os, re
import win32com.client
import pandas as pd

COLS = [
    "entity_id", "report_date", "bank_name", "currency", "account_no",
    "balance_open", "amount_in", "amount_out", "balance_close", "fx_rate", "source_file",
]

VALID_CURRENCIES = {"PLN", "VAT", "EUR", "USD"}


def _parse_date(val):
    """'기준일시 : 2026.06. 12' → '2026-06-12'"""
    if not val:
        return None
    m = re.search(r'(\d{4})[.\s]+(\d{1,2})[.\s]+(\d{1,2})', str(val))
    if m:
        y, mo, d = m.groups()
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    return None


def _clean_acct(val):
    """Strip spaces/newlines from account number."""
    if val is None:
        return None
    return re.sub(r'\s+', '', str(val))


def _to_float(val):
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _parse_sheet(sh, entity_id, source_file):
    """Parse one worksheet → list of row dicts (section 1: 현재 보유 자금 현황 only)."""
    report_date = _parse_date(sh.Cells(2, 1).Value)
    if not report_date:
        return []

    rows = []
    current_bank = None
    used = sh.UsedRange.Rows.Count

    for r in range(1, used + 1):
        v0 = sh.Cells(r, 1).Value
        v1 = sh.Cells(r, 2).Value
        v3 = sh.Cells(r, 4).Value

        # Stop at end of section 1
        if v0 is not None and str(v0).strip() == "Total":
            break

        # Propagate bank name
        if v1 is not None:
            candidate = re.sub(r'\s+', ' ', str(v1)).strip()
            # Skip header cells
            if candidate and candidate not in ("은행", "은행명", "구분"):
                current_bank = candidate

        # Only data rows with valid currency
        if not v3 or str(v3).strip() not in VALID_CURRENCIES:
            continue

        v4  = sh.Cells(r, 5).Value   # 계좌번호
        v5  = sh.Cells(r, 6).Value   # 전기잔액(현지)
        v9  = sh.Cells(r, 10).Value  # 입금
        v10 = sh.Cells(r, 11).Value  # 출금
        v11 = sh.Cells(r, 12).Value  # 이월잔액(현지)
        v12 = sh.Cells(r, 13).Value  # 환율기준일

        rows.append({
            "entity_id":    entity_id,
            "report_date":  report_date,
            "bank_name":    current_bank or "UNKNOWN",
            "currency":     str(v3).strip(),
            "account_no":   _clean_acct(v4),
            "balance_open": _to_float(v5),
            "amount_in":    _to_float(v9),
            "amount_out":   _to_float(v10),
            "balance_close": _to_float(v11),
            "fx_rate":      _to_float(v12),
            "source_file":  source_file,
        })

    return rows


def parse_all(files: dict) -> pd.DataFrame:
    """files = {entity_id: filepath}. Returns combined DataFrame."""
    xl = win32com.client.Dispatch("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False

    all_rows = []
    try:
        for entity_id, fp in files.items():
            fname = os.path.basename(fp)
            wb = xl.Workbooks.Open(fp)
            try:
                for i in range(1, wb.Sheets.Count + 1):
                    sh = wb.Sheets(i)
                    all_rows.extend(_parse_sheet(sh, entity_id, fname))
            finally:
                wb.Close(False)
    finally:
        xl.Quit()

    df = pd.DataFrame(all_rows, columns=COLS)
    df = df[df["balance_close"].notna()].copy()
    return df.drop_duplicates(subset=["entity_id", "report_date", "bank_name", "currency"])
