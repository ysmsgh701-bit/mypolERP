# -*- coding: utf-8 -*-
"""AR/AP Excel parser for LVP and ECO."""
import os, re
import pandas as pd

# KRW-based fx → PLN conversion (fallback when PLN amount missing)
USD_TO_PLN = 1370.0 / 417.6691   # ~3.28
EUR_TO_PLN = 1771.6778 / 417.6691 # ~4.24

AR_COLS = ["entity_id","invoice_no","customer","issue_date","due_date",
           "expected_date","amount_local","currency","amount_pln",
           "status","collected_date","age_bucket","source_file"]
AP_COLS = ["entity_id","invoice_no","customer","issue_date","report_month",
           "due_date","expected_date","amount_local","currency","amount_pln",
           "status","paid_date","age_bucket","source_file"]


def _to_date(val):
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, str):
        val = val.strip()
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
            try:
                return pd.to_datetime(val, format=fmt).strftime("%Y-%m-%d")
            except Exception:
                pass
        return None
    try:
        return pd.Timestamp(val).strftime("%Y-%m-%d")
    except Exception:
        return None


def _norm_status(val):
    if isinstance(val, str) and val.strip().lower() in ("y", "o"):
        return "Y"
    return "N"


def _age_bucket(status, overdue):
    if status == "Y":
        return "PAID"
    try:
        d = int(float(overdue))
    except (TypeError, ValueError):
        return "current"
    if d <= 0:
        return "current"
    if d <= 30:
        return "D30"
    if d <= 60:
        return "D60"
    if d <= 90:
        return "D90"
    return "D90+"


def _pln(row_pln, row_usd, row_eur):
    if pd.notna(row_pln) and row_pln != 0:
        return float(row_pln), "PLN", float(row_pln)
    if pd.notna(row_usd) and row_usd != 0:
        return float(row_usd), "USD", float(row_usd) * USD_TO_PLN
    if pd.notna(row_eur) and row_eur != 0:
        return float(row_eur), "EUR", float(row_eur) * EUR_TO_PLN
    return 0.0, "PLN", 0.0


def _read_sheet(fp, sheet):
    df = pd.read_excel(fp, sheet_name=sheet, header=4)
    df = df.iloc[:, 1:]         # drop blank col 0
    df.columns = df.columns.str.strip()
    # drop rows where first col (Issue date) is blank or summary text
    col0 = df.columns[0]
    df = df[df[col0].notna()].copy()
    df = df[~df[col0].astype(str).str.match(r'^[A-Za-z\s가-힣]{4,}$')].copy()
    return df.reset_index(drop=True)


def parse_ar(fp, entity_id):
    df = _read_sheet(fp, "AR")
    fname = os.path.basename(fp)
    rows = []
    for _, r in df.iterrows():
        pln_col = next((c for c in df.columns if "PLN" in c.upper() and "net" in c.lower()
                        and "gross" not in c.lower() and "total" not in c.lower()), None)
        usd_col = next((c for c in df.columns if "USD" in c.upper() and "net" in c.lower()
                        and "gross" not in c.lower()), None)
        eur_col = next((c for c in df.columns if "EUR" in c.upper() and "net" in c.lower()), None)
        _sc = [c for c in df.columns if "payment status" in c.lower()]
        status_col = _sc[-1] if _sc else None
        overdue_col = next((c for c in df.columns if "Overdue" in c or "overdue" in c.lower()), None)
        deadline_col = next((c for c in df.columns if "Deadline" in c or "deadline" in c.lower()), None)
        expected_col = next((c for c in df.columns if "수금" in str(c)), None)
        cust_col = next((c for c in df.columns if "Customer" in c or "customer" in c.lower()), None)
        inv_col = next((c for c in df.columns if "Invoice" in c or "invoice" in c.lower()), None)
        paid_date_col = next((c for c in df.columns if "Payemnt date" in c or "Payment date" in c), None)

        amount_local, currency, amount_pln = _pln(
            r.get(pln_col) if pln_col else None,
            r.get(usd_col) if usd_col else None,
            r.get(eur_col) if eur_col else None,
        )
        status_val = r.get(status_col) if status_col else None
        status = _norm_status(status_val)
        overdue = r.get(overdue_col) if overdue_col else None
        inv_raw = str(r.get(inv_col, "")).strip() if inv_col else ""

        rows.append({
            "entity_id": entity_id,
            "invoice_no": inv_raw or None,
            "customer": str(r.get(cust_col, "")).strip() if cust_col else None,
            "issue_date": _to_date(r.iloc[0]),
            "due_date": _to_date(r.get(deadline_col)) if deadline_col else None,
            "expected_date": _to_date(r.get(expected_col)) if expected_col else None,
            "amount_local": amount_local,
            "currency": currency,
            "amount_pln": amount_pln,
            "status": status,
            "collected_date": _to_date(r.get(paid_date_col)) if paid_date_col else None,
            "age_bucket": _age_bucket(status, overdue),
            "source_file": fname,
        })

    df_out = pd.DataFrame(rows, columns=AR_COLS)
    df_out = df_out[df_out["invoice_no"].notna() & (df_out["invoice_no"] != "")]
    return df_out


def parse_ap(fp, entity_id):
    df = _read_sheet(fp, "AP")
    fname = os.path.basename(fp)
    rows = []
    for _, r in df.iterrows():
        pln_col = next((c for c in df.columns if "PLN" in c.upper() and "net" in c.lower()
                        and "gross" not in c.lower() and "total" not in c.lower()), None)
        usd_col = next((c for c in df.columns if "USD" in c.upper() and "net" in c.lower()
                        and "gross" not in c.lower()), None)
        eur_col = next((c for c in df.columns if "EUR" in c.upper() and "net" in c.lower()), None)
        _sc = [c for c in df.columns if "payment status" in c.lower()]
        status_col = _sc[-1] if _sc else None
        overdue_col = next((c for c in df.columns if "Overdue" in c or "overdue" in c.lower()), None)
        deadline_col = next((c for c in df.columns if "Deadline" in c or "deadline" in c.lower()), None)
        expected_col = next((c for c in df.columns if "수금" in str(c)), None)
        cust_col = next((c for c in df.columns if "Customer" in c or "customer" in c.lower()), None)
        inv_col = next((c for c in df.columns if "Invoice" in c or "invoice" in c.lower()), None)
        month_col = next((c for c in df.columns if "Reporting month" in c or "SALDEO" in c), None)
        paid_col = next((c for c in df.columns if "Payemnt date" in c or "Payment date" in c), None)

        amount_local, currency, amount_pln = _pln(
            r.get(pln_col) if pln_col else None,
            r.get(usd_col) if usd_col else None,
            r.get(eur_col) if eur_col else None,
        )
        status_val = r.get(status_col) if status_col else None
        status = _norm_status(status_val)
        overdue = r.get(overdue_col) if overdue_col else None
        inv_raw = str(r.get(inv_col, "")).strip() if inv_col else ""

        # Deadline: sometimes "paid dd.mm.yyyy" text
        deadline_raw = r.get(deadline_col) if deadline_col else None
        due_date = _to_date(deadline_raw)

        rows.append({
            "entity_id": entity_id,
            "invoice_no": inv_raw or None,
            "customer": str(r.get(cust_col, "")).strip() if cust_col else None,
            "issue_date": _to_date(r.iloc[0]),
            "report_month": str(r.get(month_col, "")).strip() if month_col else None,
            "due_date": due_date,
            "expected_date": _to_date(r.get(expected_col)) if expected_col else None,
            "amount_local": amount_local,
            "currency": currency,
            "amount_pln": amount_pln,
            "status": status,
            "paid_date": _to_date(r.get(paid_col)) if paid_col else None,
            "age_bucket": _age_bucket(status, overdue),
            "source_file": fname,
        })

    df_out = pd.DataFrame(rows, columns=AP_COLS)
    df_out = df_out[df_out["invoice_no"].notna() & (df_out["invoice_no"] != "")]
    return df_out
