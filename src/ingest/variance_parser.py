# -*- coding: utf-8 -*-
"""Parse plan P&L and item-level plan/actual from 경영실적 추가장표.

Sources
-------
1. [26 폴란드] / [26 에코] sheets → pl_plan table  (entity PLN monthly plan)
   File: 3.로지스_경영실적 추가장표(26년)_5월_전략본부_AJ LVP_AJ ECO_.xlsx
   Rows: R4=영업수익, R11=영업비용, R27=매출총이익, R29=판관비, R57=영업이익
   Cols: C3=1월, C4=2월, C5=3월, C6=4월, C7=5월

2. [2026] sheet → item_variance table (item-level plan vs actual, PLN)
   File: 로지스_해외법인_실적_아이템별_26년_취합.xlsx
   법인명 ∈ {폴란드, 에코}

3. [LV증감사유] / [ECO증감사유] → sga_variance table (SG&A MoM analysis)
   File: 로지스_해외법인_판관비_증감사유_26년_취합.xlsx
"""
import os, glob
import win32com.client
import pandas as pd

BASE = r"C:\Users\User\Desktop\Claude\Polandupgrade\inputs\아이템별 실적\5월\[해외법인] 5월 결산 회신 요청 건"

PLAN_FILE_PAT = "3.로지스_경영실적 추가장표(26년)_5월_전략본부_AJ LVP_AJ ECO_.xlsx"
ITEM_FILE_PAT = "로지스_해외법인_실적_아이템별_26년_취합.xlsx"
SGA_FILE_PAT  = "로지스_해외법인_판관비_증감사유_26년_취합.xlsx"

PLAN_ROWS = {
    "revenue":      4,
    "cogs":         11,
    "gross_profit": 27,
    "sga":          29,
    "op_income":    57,
}
MONTH_COLS = {1: 3, 2: 4, 3: 5, 4: 6, 5: 7}  # month_no → col index

ENTITY_SHEETS = {
    "LVP": "26 폴란드",
    "ECO": "26 에코",
}


def _v(cell):
    v = cell.Value
    if v is None: return None
    try:
        f = float(v)
        return None if abs(f) > 1e12 else f
    except (TypeError, ValueError):
        return None


def parse_pl_plan(xl):
    """Returns DataFrame for pl_plan table."""
    fp = os.path.join(BASE, PLAN_FILE_PAT)
    wb = xl.Workbooks.Open(fp, UpdateLinks=False, ReadOnly=True)
    rows = []
    try:
        for entity_id, sh_name in ENTITY_SHEETS.items():
            sh = wb.Sheets(sh_name)
            for month_no, col in MONTH_COLS.items():
                rev = _v(sh.Cells(PLAN_ROWS["revenue"], col))
                if not rev:
                    continue
                rows.append({
                    "entity_id":    entity_id,
                    "period":       f"2026-{month_no:02d}",
                    "revenue":      rev,
                    "cogs":         _v(sh.Cells(PLAN_ROWS["cogs"], col)),
                    "gross_profit": _v(sh.Cells(PLAN_ROWS["gross_profit"], col)),
                    "sga":          _v(sh.Cells(PLAN_ROWS["sga"], col)),
                    "op_income":    _v(sh.Cells(PLAN_ROWS["op_income"], col)),
                    "currency":     "PLN",
                    "source_file":  PLAN_FILE_PAT,
                })
    finally:
        wb.Close(False)
    return pd.DataFrame(rows)


def parse_item_variance(xl):
    """Returns DataFrame for item_variance table (plan vs actual by item/month)."""
    fp = os.path.join(BASE, ITEM_FILE_PAT)
    wb = xl.Workbooks.Open(fp, UpdateLinks=False, ReadOnly=True)
    rows = []
    try:
        sh = wb.Sheets("2026")
        # scan until empty month column
        for r in range(4, 500):
            month_v = sh.Cells(r, 1).Value
            entity_v = sh.Cells(r, 2).Value
            if month_v is None and entity_v is None:
                continue
            if entity_v not in ("폴란드", "에코"):
                continue
            try:
                month_no = int(float(month_v))
            except (TypeError, ValueError):
                continue
            if month_no < 1 or month_no > 5:
                continue

            plan_rev   = _v(sh.Cells(r, 9))
            actual_rev = _v(sh.Cells(r, 10))
            if plan_rev is None and actual_rev is None:
                continue

            ach_raw = sh.Cells(r, 11).Value
            try:
                ach = float(ach_raw) if ach_raw not in (None, "-") else None
            except (TypeError, ValueError):
                ach = None

            rows.append({
                "entity_id":    "LVP" if entity_v == "폴란드" else "ECO",
                "period":       f"2026-{month_no:02d}",
                "item_type":    sh.Cells(r, 3).Value,
                "item_category":sh.Cells(r, 4).Value,
                "item_name":    sh.Cells(r, 5).Value,
                "qty":          _v(sh.Cells(r, 6)),
                "plan_rev":     plan_rev,
                "actual_rev":   actual_rev,
                "achieve_rate": ach,
                "plan_cogs":    _v(sh.Cells(r, 12)),
                "actual_cogs":  None,  # separate tracking needed
                "currency":     "PLN",
                "source_file":  ITEM_FILE_PAT,
            })
    finally:
        wb.Close(False)
    return pd.DataFrame(rows)


def parse_sga_variance(xl):
    """Returns DataFrame for sga_variance table (SG&A MoM delta with reason)."""
    fp = os.path.join(BASE, SGA_FILE_PAT)
    wb = xl.Workbooks.Open(fp, UpdateLinks=False, ReadOnly=True)
    rows = []
    ERROR_VAL = -2146826281  # Excel formula error sentinel
    try:
        for entity_id, sh_name in [("LVP", "LV증감사유"), ("ECO", "ECO증감사유")]:
            sh = wb.Sheets(sh_name)
            for r in range(4, 40):
                item = sh.Cells(r, 1).Value
                if item is None:
                    continue
                item = str(item).strip()
                if not item or item.startswith("*"):
                    continue

                prev_v  = _v(sh.Cells(r, 2))
                curr_v  = _v(sh.Cells(r, 3))
                delta_v = _v(sh.Cells(r, 4))
                pct_raw = sh.Cells(r, 5).Value
                reason  = sh.Cells(r, 6).Value

                # skip formula error rows
                try:
                    if pct_raw is not None and abs(float(pct_raw)) > 1e6:
                        pct_raw = None
                except (TypeError, ValueError):
                    pass

                rows.append({
                    "entity_id":  entity_id,
                    "period":     "2026-05",  # 이 파일은 5월 당월 기준
                    "item":       item,
                    "prev_amt":   prev_v,
                    "curr_amt":   curr_v,
                    "delta_amt":  delta_v,
                    "delta_pct":  float(pct_raw) if pct_raw is not None else None,
                    "reason":     str(reason).strip() if reason else None,
                    "currency":   "PLN",
                    "source_file": SGA_FILE_PAT,
                })
    finally:
        wb.Close(False)
    return pd.DataFrame(rows)


def parse_all():
    import pythoncom
    pythoncom.CoInitialize()
    xl = win32com.client.DispatchEx("Excel.Application")
    xl.Visible = False
    xl.DisplayAlerts = False
    try:
        df_plan  = parse_pl_plan(xl)
        df_items = parse_item_variance(xl)
        df_sga   = parse_sga_variance(xl)
    finally:
        xl.Quit()
    return df_plan, df_items, df_sga


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    df_plan, df_items, df_sga = parse_all()

    print(f"=== pl_plan: {len(df_plan)}행 ===")
    for _, r in df_plan.iterrows():
        print(f"  {r['entity_id']} {r['period']} | 매출={r['revenue']/1e3:.0f}K | 영업이익={r['op_income']/1e3:.0f}K PLN")

    print(f"\n=== item_variance: {len(df_items)}행 ===")
    for _, r in df_items.iterrows():
        print(f"  {r['entity_id']} {r['period']} {r['item_category']} | 계획={r['plan_rev']} 실적={r['actual_rev']}")

    print(f"\n=== sga_variance: {len(df_sga)}행 ===")
    for _, r in df_sga.iterrows():
        if r['delta_amt'] and abs(r['delta_amt']) > 1000:
            print(f"  {r['entity_id']} {r['item']}: {r['prev_amt']} → {r['curr_amt']} ({r['delta_pct']:.1%}) {r['reason'] or ''}")
