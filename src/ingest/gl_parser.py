# -*- coding: utf-8 -*-
"""
GL Excel → normalized DataFrame 파서.
LV (16컬럼) / ECO (17컬럼) 양쪽 지원.
"""
import re
import pandas as pd
from pathlib import Path

# ── 표준 컬럼 이름 매핑 ───────────────────────────────────────────────────
# LV: 16컬럼
LV_COL_MAP = {
    "Journal no.":              "journal_no",
    "Partial journal no.":      "partial_no",
    "Journal":                  "journal_type",
    "Posting date":             "posting_date",
    "Operation date":           "operation_date",
    "Document":                 "document",
    "Account":                  "account_code",
    "Con. acc.":                "contra_account",
    "Amount Wn":                "amount_wn",
    "Amount Ma":                "amount_ma",
    "Accounting ID":            "accounting_id",
    "Description":              "description",
    "Entity's name":            "entity_name",
    "Amount Wn in currency":    "amount_wn_cur",
    "Amount Ma in currency":    "amount_ma_cur",
    "Currency":                 "currency",
}

# ECO: 17컬럼 (Journal 없음, kraj + Date of Issue 추가)
ECO_COL_MAP = {
    "Journal no.":              "journal_no",
    "Partial journal no.":      "partial_no",
    "Posting date":             "posting_date",
    "Operation date":           "operation_date",
    "Document":                 "document",
    "Account":                  "account_code",
    "Con. acc.":                "contra_account",
    "Amount Wn":                "amount_wn",
    "Amount Ma":                "amount_ma",
    "Accounting ID":            "accounting_id",
    "Description":              "description",
    "Entity's name":            "entity_name",
    "Amount Wn in currency":    "amount_wn_cur",
    "Amount Ma in currency":    "amount_ma_cur",
    "Currency":                 "currency",
    "kraj":                     "country",
    "Date of Issue":            "issue_date",
}

STANDARD_COLS = [
    "journal_no", "partial_no", "journal_type", "posting_date", "operation_date",
    "document", "account_code", "contra_account", "amount_wn", "amount_ma",
    "accounting_id", "description", "entity_name",
    "amount_wn_cur", "amount_ma_cur", "currency",
    "country", "issue_date",
]


def _clean_amount(v) -> float:
    """폴란드 숫자 형식(공백 천단위 구분자) → float."""
    if pd.isna(v):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(" ", "").replace(" ", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _clean_date(v) -> str | None:
    """날짜 → YYYY-MM-DD 문자열. 변환 불가 시 None."""
    if pd.isna(v):
        return None
    if isinstance(v, str):
        v = v.strip()
        if re.match(r"\d{4}-\d{2}-\d{2}", v):
            return v[:10]
        m = re.match(r"(\d{2})\.(\d{2})\.(\d{4})", v)
        if m:
            return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        return None
    try:
        ts = pd.Timestamp(v)
        return ts.strftime("%Y-%m-%d")
    except Exception:
        return None


def _detect_entity(columns: list[str]) -> str:
    """컬럼 목록으로 LV/ECO 판별."""
    col_set = set(columns)
    if "Journal" in col_set and "kraj" not in col_set:
        return "LV"
    if "kraj" in col_set:
        return "ECO"
    # fallback: col 수로 판별
    return "LV" if len(columns) == 16 else "ECO"


def parse_gl_file(path: str | Path, entity_override: str | None = None) -> pd.DataFrame:
    """
    GL Excel 파일 전체 파싱 → 표준 컬럼 DataFrame 반환.
    모든 시트를 합쳐 반환. source_sheet 컬럼에 시트명 포함.
    """
    path = Path(path)
    xl = pd.ExcelFile(path)
    frames = []

    for sheet in xl.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet, dtype=str)
        if df.empty:
            continue
        # trailing/leading space 제거 (Symfonia 내보내기 특성)
        df.columns = df.columns.str.strip()

        entity = entity_override or _detect_entity(list(df.columns))
        col_map = LV_COL_MAP if entity == "LV" else ECO_COL_MAP

        # 실제 파일 컬럼 → 표준 컬럼으로 rename
        rename_dict = {}
        for raw_col, std_col in col_map.items():
            if raw_col in df.columns:
                rename_dict[raw_col] = std_col
        df = df.rename(columns=rename_dict)

        # account_code 없는 행 제거 (헤더 반복행, 합계행 등)
        if "account_code" not in df.columns:
            print(f"  [{entity}] {sheet}: account_code 컬럼 없음 → 스킵")
            continue
        df = df[df["account_code"].notna() & (df["account_code"] != "")].copy()

        # 금액 정제
        for col in ["amount_wn", "amount_ma", "amount_wn_cur", "amount_ma_cur"]:
            if col in df.columns:
                df[col] = df[col].apply(_clean_amount)
            else:
                df[col] = 0.0

        # 날짜 정제
        for col in ["posting_date", "operation_date", "issue_date"]:
            if col in df.columns:
                df[col] = df[col].apply(_clean_date)
            else:
                df[col] = None

        # period 파생 (posting_date YYYY-MM)
        df["period"] = df["posting_date"].apply(
            lambda d: d[:7] if isinstance(d, str) and len(d) >= 7 else None
        )

        # 누락 표준 컬럼 채우기
        for col in STANDARD_COLS:
            if col not in df.columns:
                df[col] = None

        df["source_file"]  = path.name
        df["source_sheet"] = sheet
        df["source_row"]   = range(len(df))   # 시트 내 행 번호
        df["entity_id"]    = entity

        frames.append(df[STANDARD_COLS + ["period", "source_file", "source_sheet", "source_row", "entity_id"]])

    if not frames:
        return pd.DataFrame(columns=STANDARD_COLS + ["period", "source_file", "source_sheet", "entity_id"])

    result = pd.concat(frames, ignore_index=True)

    # period 없는 행 로그
    null_period = result["period"].isna().sum()
    if null_period:
        print(f"  [경고] {path.name}: period null {null_period}개 (posting_date 파싱 실패)")

    print(f"  [{result['entity_id'].iloc[0]}] {path.name}: {len(result):,}행 파싱 완료 "
          f"({result['period'].dropna().min()} ~ {result['period'].dropna().max()})")
    return result


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    BASE = r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\재무"
    lv  = parse_gl_file(f"{BASE}/[GL] AJ Logisvalue 2022-2026.xlsx", "LV")
    eco = parse_gl_file(f"{BASE}/[GL] AJ ECO 2023-2026.xlsx", "ECO")
    print(f"\nLV 총 {len(lv):,}행 | ECO 총 {len(eco):,}행")
    print("\nLV 샘플:")
    print(lv[["posting_date","account_code","entity_name","amount_wn","amount_ma","currency"]].head(5).to_string())
    print("\nECO 샘플:")
    print(eco[["posting_date","account_code","entity_name","amount_wn","amount_ma","currency","country"]].head(5).to_string())
