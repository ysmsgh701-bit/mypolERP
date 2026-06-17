# -*- coding: utf-8 -*-
"""Bank statement parser: CITI (xlsx) and PKO (xls)."""
import os, re
import pandas as pd

ENTITY_LV = "LVP"

BANK_COLS = [
    "entity_id", "bank_name", "account_no", "txn_date", "value_date",
    "amount", "currency", "balance_end", "txn_type", "description",
    "counterpart", "source_file", "source_row",
]

def _to_date(val):
    if pd.isna(val):
        return None
    if isinstance(val, str):
        val = val.strip()
        for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d-%m-%Y"):
            try:
                return pd.to_datetime(val, format=fmt).strftime("%Y-%m-%d")
            except Exception:
                pass
        return None
    try:
        return pd.Timestamp(val).strftime("%Y-%m-%d")
    except Exception:
        return None

def _extract_counterpart(dane_str):
    if not isinstance(dane_str, str):
        return None
    m = re.search(r"Nazwa i adres Kontrahenta:\s*([^|]+)", dane_str)
    if m:
        return m.group(1).strip()[:200]
    return None

def parse_citi(filepath):
    df = pd.read_excel(filepath, sheet_name="SAH_Klient", header=8)
    df.columns = df.columns.str.strip()
    df = df.dropna(subset=["Rachunek"])
    df = df[df["Waluta"].notna()].reset_index(drop=True)

    rows = []
    for i, row in df.iterrows():
        dc = str(row.get("D/C", "")).strip().upper()
        try:
            kwota = float(row["Kwota"])
        except (TypeError, ValueError):
            kwota = 0.0
        amount = kwota if dc == "C" else -kwota

        rows.append({
            "entity_id": ENTITY_LV,
            "bank_name": "CITI",
            "account_no": str(row.get("Nr IBAN", "")).strip(),
            "txn_date": _to_date(row.get("Data Transakcji")),
            "value_date": _to_date(row.get("Data Waluty")),
            "amount": amount,
            "currency": str(row.get("Waluta", "PLN")).strip(),
            "balance_end": None,
            "txn_type": str(row.get("Szczegoly Transakcji", "")) if pd.notna(row.get("Szczegoly Transakcji")) else None,
            "description": str(row.get("Narracja", "")) if pd.notna(row.get("Narracja")) else None,
            "counterpart": str(row.get("Nazwa Kontrahenta", ""))[:200] if pd.notna(row.get("Nazwa Kontrahenta")) else None,
            "source_file": os.path.basename(filepath),
            "source_row": i,
        })

    return pd.DataFrame(rows, columns=BANK_COLS)


def _get_pko_account(filepath):
    try:
        df = pd.read_excel(filepath, sheet_name="Kryteria wyszukiwania", header=None)
        for _, r in df.iterrows():
            if str(r.iloc[0]).strip().lower().startswith("rachunek"):
                val = str(r.iloc[1]).strip()
                nums = re.sub(r"\D", "", val)
                if len(nums) >= 20:
                    return nums
    except Exception:
        pass
    return None


def parse_pko(filepath):
    account_no = _get_pko_account(filepath)
    df = pd.read_excel(filepath, sheet_name="Dane", header=0)
    df.columns = df.columns.str.strip()
    # drop summary/empty rows
    df = df[df["Data operacji"].notna()].reset_index(drop=True)

    rows = []
    for i, row in df.iterrows():
        try:
            amount = float(row["Kwota"])
        except (TypeError, ValueError):
            amount = 0.0

        try:
            bal = float(row["Saldo po operacji"])
        except (TypeError, ValueError):
            bal = None

        dane = str(row.get("Dane operacji", "")) if pd.notna(row.get("Dane operacji")) else ""

        rows.append({
            "entity_id": ENTITY_LV,
            "bank_name": "PKO",
            "account_no": account_no,
            "txn_date": _to_date(row.get("Data operacji")),
            "value_date": _to_date(row.get("Data waluty")),
            "amount": amount,
            "currency": str(row.get("Waluta", "PLN")).strip(),
            "balance_end": bal,
            "txn_type": str(row.get("Typ operacji", "")) if pd.notna(row.get("Typ operacji")) else None,
            "description": dane[:300] if dane else None,
            "counterpart": _extract_counterpart(dane),
            "source_file": os.path.basename(filepath),
            "source_row": i,
        })

    return pd.DataFrame(rows, columns=BANK_COLS)


def collect_bank_files(bank_dir):
    """Returns list of (parser_type, filepath) for all parseable bank files."""
    files = []
    lv_dir = os.path.join(bank_dir, "LV")
    if not os.path.isdir(lv_dir):
        return files

    for root, _, fnames in os.walk(lv_dir):
        for fn in fnames:
            fp = os.path.join(root, fn)
            lower = fn.lower()
            if lower.endswith(".pdf"):
                continue
            if "citi" in lower and lower.endswith(".xlsx"):
                files.append(("CITI", fp))
            elif lower.endswith(".xls") and "pko" in root.lower():
                files.append(("PKO", fp))
    return files
