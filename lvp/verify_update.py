# -*- coding: utf-8 -*-
import xlwings as xw, os, json
BASE = r"C:\Users\User\Desktop\Claude\Polandupgrade"
LVP_DATA = os.path.join(BASE, "lvp_data.json")

LVP = os.path.join(BASE, "LVP_Cash_Forecast_v4.xlsx")

def sv(v):
    if v is None: return ""
    if hasattr(v, "strftime"): return v.strftime("%Y-%m-%d")
    if isinstance(v, float) and v == int(v): return str(int(v))
    return str(v)

app = xw.App(visible=False)
try:
    wb = app.books.open(LVP)
    sheets = [s.name for s in wb.sheets]
    print("Sheets:", sheets)

    with open(LVP_DATA, encoding="utf-8") as f:
        orig_count = len(json.load(f)["ar"])

    ar = wb.sheets["AR_원장(매출)"]
    last = ar.range("A4").end("down").row
    print(f"\nAR: rows 5~{last} ({last-4} entries, orig={orig_count})")
    for r in range(5, last+1):
        row = ar.range(f"A{r}:N{r}").value
        if row[0] is None: break
        yn = sv(row[12])
        inv = sv(row[1])
        cust = sv(row[2])[:20]
        pln = row[10]
        flag = "NEW" if row[0] and int(float(str(row[0]))) > orig_count else ""
        print(f"  {sv(row[0]):>3}|{inv:<22}|{cust:<20}|{sv(row[5]):<4}|PLN {pln or 0:>12.2f}|{yn}  {flag}")

    ap = wb.sheets["AP_원장(매입)"]
    last_ap = ap.range("A4").end("down").row
    print(f"\nAP: rows 5~{last_ap} ({last_ap-4} entries)")
    for r in range(5, min(15, last_ap)+1):
        row = ap.range(f"A{r}:N{r}").value
        print(f"  {sv(row[0]):>3}|{sv(row[1]):<25}|{sv(row[2])[:20]:<20}|{sv(row[5]):<4}|PLN {(row[10] or 0):>12.2f}|{sv(row[12])}")

    # check backup exists (타임스탬프 시트명 탐색)
    bk_names = [s.name for s in wb.sheets if s.name.startswith("AP_백업")]
    if bk_names:
        for bk_name in bk_names:
            bk_last = wb.sheets[bk_name].range("A4").end("down").row
            print(f"\n{bk_name}: {bk_last-4} rows (backup OK)")
    else:
        print("\nAP_백업: NOT FOUND")

    wb.close()
finally:
    app.quit()
