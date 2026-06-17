# -*- coding: utf-8 -*-
"""Poland ERP — AJ Portal 스타일 대시보드 (탭 분리)"""
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DB = r"C:\Users\User\Desktop\Claude\Poland_ERP\data\db\poland_erp.db"

st.set_page_config(page_title="Poland ERP", layout="wide", initial_sidebar_state="collapsed")

# ── CSS ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
html, body, [class*="css"] {
    font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', 'Noto Sans KR', sans-serif;
}
header[data-testid="stHeader"] { display:none; }
#MainMenu { visibility:hidden; }
footer { visibility:hidden; }
.main .block-container { padding: 0 0 2rem 0; max-width:100%; background:#F4F6FA; }

/* 상단 헤더 바 */
.top-header {
    background: #1B2D4F;
    padding: 0 2rem;
    display: flex; align-items: center; gap: 16px;
    height: 56px; margin-bottom: 0;
}
.top-header-logo {
    background: #E85C2C; border-radius: 50%;
    width: 32px; height: 32px;
    display:inline-flex; align-items:center; justify-content:center;
    font-size:13px; font-weight:900; color:white;
}
.top-header-title { font-size:17px; font-weight:700; color:white; }
.top-header-user {
    margin-left:auto; font-size:13px; color:rgba(255,255,255,0.65);
}
.top-header-user strong { color:white; }

/* 탭 바 */
.tab-bar {
    background: white;
    border-bottom: 1px solid #DDE3EE;
    padding: 0 2rem;
    display: flex; gap: 0;
}
.tab-item {
    padding: 14px 24px;
    font-size: 14px; color: #666;
    border-bottom: 3px solid transparent;
    cursor: pointer; white-space: nowrap;
}
.tab-item.active { color: #1B2D4F; font-weight:700; border-bottom: 3px solid #1B3A6B; }

/* 페이지 본문 */
.page-body { padding: 1.6rem 2rem; }

/* 섹션 헤더 */
.sec-h {
    border-left: 4px solid #1B3A6B;
    padding: 2px 0 2px 12px;
    font-size: 17px; font-weight:700; color:#1B2D4F;
    margin: 0 0 0.3rem 0;
}
.sec-sub { font-size:12px; color:#888; margin-bottom:1.2rem; }

/* 메트릭 카드 */
.m-row { display:flex; gap:1rem; margin-bottom:1.2rem; flex-wrap:wrap; }
.m-card {
    flex:1; min-width:160px;
    background:white; border:1px solid #DDE3EE; border-radius:8px;
    padding:1.1rem 1.3rem; border-top: 3px solid #1B3A6B;
}
.m-card.g { border-top-color:#1B7A4B; }
.m-card.o { border-top-color:#E85C2C; }
.m-card.p { border-top-color:#5B3EA8; }
.m-label { font-size:11px; color:#999; margin-bottom:5px; }
.m-val { font-size:22px; font-weight:700; color:#1B2D4F; line-height:1.2; }
.m-sub { font-size:11px; color:#bbb; margin-top:3px; }

/* ERP 테이블 */
.erp-wrap { background:white; border:1px solid #DDE3EE; border-radius:6px; overflow:auto; }
.erp-t { width:100%; border-collapse:collapse; font-size:13px; }
.erp-t th {
    background:#EBF0F8; color:#1B2D4F; font-weight:600;
    padding:9px 14px; border-bottom:2px solid #C5D0E0; text-align:center;
    white-space:nowrap; position:sticky; top:0;
}
.erp-t td { padding:8px 14px; border-bottom:1px solid #EEF1F6; color:#333; }
.erp-t tr:hover td { background:#F7F9FD; }
.erp-t td.r { text-align:right; font-variant-numeric:tabular-nums; }
.erp-t td.c { text-align:center; }

/* 알림 박스 */
.info-box {
    background:#EBF3FF; border:1px solid #B8D0F0; border-left:4px solid #1B3A6B;
    border-radius:4px; padding:10px 14px; font-size:13px; color:#1B2D4F;
    margin-bottom:1rem;
}
.warn-box {
    background:#FFF8ED; border:1px solid #F5D5A0; border-left:4px solid #E8A020;
    border-radius:4px; padding:10px 14px; font-size:13px; color:#7A4A00;
    margin-bottom:1rem;
}
.need-box {
    background:#FFF0F0; border:1px solid #F5C0C0; border-left:4px solid #E85C2C;
    border-radius:4px; padding:12px 16px; font-size:13px; color:#7A1B1B;
    margin-bottom:1rem;
}
.need-box ul { margin:6px 0 0 0; padding-left:18px; }
.need-box li { margin:3px 0; }

/* 스트림릿 탭 UI 오버라이드 */
[data-testid="stTabs"] > div:first-child {
    background: white;
    border-bottom: 1px solid #DDE3EE;
    padding: 0 0.5rem;
    gap: 0;
}
[data-testid="stTabs"] button {
    font-family: 'Malgun Gothic', sans-serif !important;
    font-size: 14px !important;
    padding: 12px 20px !important;
    color: #666 !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
    color: #1B2D4F !important;
    font-weight: 700 !important;
    border-bottom: 3px solid #1B3A6B !important;
}
[data-testid="stTabsContent"] { padding: 1.5rem 1.5rem; background: #F4F6FA; }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load(q):
    conn = sqlite3.connect(DB)
    df = pd.read_sql_query(q, conn)
    conn.close()
    return df

def fmt(v, pct=False, dec=0):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "-"
    if pct: return f"{v:.1%}"
    return f"{v:,.{dec}f}"


# ── 상단 헤더 ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="top-header">
    <div class="top-header-logo">AJ</div>
    <div class="top-header-title">Poland ERP</div>
    <div class="top-header-user">AJ LogisValue Poland &nbsp;|&nbsp; <strong>윤석민 님</strong></div>
</div>
""", unsafe_allow_html=True)


# ── 탭 ───────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "업무 가이드",
    "아이템별 실적",
    "채권 / 채무",
    "자금",
    "세무",
    "계획 비교",
])


# ════════════════════════════════════════════════════════════════════════
# TAB 2 : 아이템별 실적
# ════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown('<div class="sec-h">아이템별 실적</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-sub">취합 파일 기준 · 현지통화 · 2026년 (1~5월)</div>', unsafe_allow_html=True)

    with st.expander("📁 데이터 출처 및 구성 방식", expanded=False):
        st.markdown("""
**현재 적재 파일 (DB perf_item 기준)**

| 파일 | 경로 | 기간 | 행 수 |
|------|------|------|-------|
| 로지스_해외법인_실적_아이템별_26년_취합.xlsx | inputs/아이템별 실적/5월/[해외법인] 5월 결산 회신 요청 건/ | 2026-01~05 | 214행 |

> 매월 최신 취합 파일 수령 시 → `perf_item_loader.py` 재실행 필요

**현재 적재 파일 (DB pl_monthly 기준 — 결산 영업이익 차트)**

| 법인 | 파일 | 소스 | 단위 | 기간 |
|------|------|------|------|------|
| ECO | Updated Internal P&L.xlsx | N월 재무/ECO\*\*/ | KRW | 2026-01~05 |
| LVP | AJ LOGISVALUE POLAND P&L 01-05 2026.xlsm | 5월 재무/LV/Report for May 2026/ | PLN | 2026-01~05 |

> 매월 업데이트 시 → `pl_loader.py` 재실행 (자동 탐색 + INSERT OR REPLACE)

**추출 컬럼 (취합 파일 '2026' 시트 기준)**

| 표시명 | 원본 컬럼 | 비고 |
|--------|-----------|------|
| 기간 | 월 (정수) + 파일연도 | YYYY-MM 변환 |
| 법인 | 법인명 (폴란드/에코/미국) | LVP=폴란드, ECO=에코 |
| 아이템 | 아이템 (대분류) | 포장재/물류/CKD/기타 |
| 중분류 | 중분류 | ford/BMW/MEB EVO 등 |
| 소분류 | 소분류 (프로젝트/업체명) | |
| 납품량 | 납품량 (수량) | |
| 매출계획 | 매출(현지통화) — 계획 | PLN/USD 혼재 |
| 매출실적 | 매출(현지통화) — 실적 | |
| 달성률 | 달성률 | 실적/계획 |
| 매입원가 | 매입(현지통화) — 실적 | |
| 이익률 | 이익률 | (매출-매입)/매출 |

**주의사항**
- 통화 혼재: 폴란드(PLN), 미국(USD) — 현지통화 그대로 표시, PLN 환산 미적용
- 취합 파일이 누적 구조이므로 최신 파일(5월)이 이전 월 데이터를 포함
- 아이템별 실적은 법인(폴란드/에코) 구분이 파일 내 명시되어 있으나, 일부 항목은 공통 계상
        """)

    df = load("SELECT * FROM perf_item ORDER BY period, entity_region, item_cat")
    try:
        df_pl = load("SELECT * FROM pl_monthly WHERE entity_id='ECO' ORDER BY period")
    except Exception:
        df_pl = pd.DataFrame(columns=["entity_id","period","revenue","cogs","gross_profit","sga","op_income","net_income","currency"])

    c1, c2, c3 = st.columns([2,2,3])
    periods  = sorted(df["period"].unique())
    entities = sorted(df["entity_region"].dropna().unique())
    items    = sorted(df["item_cat"].dropna().unique())

    sel_p = c1.multiselect("기간", periods, default=periods)
    sel_e = c2.multiselect("법인", entities,
                            default=[e for e in entities if e != "미국"])
    sel_i = c3.multiselect("아이템", items, default=items)

    fdf = df[
        df["period"].isin(sel_p) &
        df["entity_region"].isin(sel_e) &
        df["item_cat"].isin(sel_i)
    ].copy()

    rev   = fdf["rev_actual"].sum()
    cost  = fdf["cost_actual"].sum()
    prof  = rev - cost
    mg    = prof / rev if rev else 0

    st.markdown(f"""
    <div class="m-row">
        <div class="m-card">
            <div class="m-label">매출 실적</div>
            <div class="m-val">{rev:,.0f}</div>
            <div class="m-sub">현지통화 합산</div>
        </div>
        <div class="m-card g">
            <div class="m-label">매입 원가</div>
            <div class="m-val">{cost:,.0f}</div>
            <div class="m-sub">직접비 기준</div>
        </div>
        <div class="m-card o">
            <div class="m-label">이익률</div>
            <div class="m-val">{mg:.1%}</div>
            <div class="m-sub">(매출-원가)/매출</div>
        </div>
        <div class="m-card p">
            <div class="m-label">아이템 수</div>
            <div class="m-val">{len(fdf)}</div>
            <div class="m-sub">필터 적용 기준</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    COLORS = {"폴란드":"#1B3A6B","에코":"#2A7A4B","미국":"#E85C2C"}

    ch1, ch2 = st.columns(2)
    agg = fdf.groupby(["period","entity_region"])["rev_actual"].sum().reset_index()
    if not agg.empty:
        fig = px.bar(agg, x="period", y="rev_actual", color="entity_region",
                     barmode="group", color_discrete_map=COLORS,
                     title="법인별 월간 매출 실적",
                     labels={"rev_actual":"매출","period":"기간","entity_region":"법인"})
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                          legend=dict(orientation="h", y=1.08, font=dict(size=11)),
                          margin=dict(l=0,r=0,t=36,b=0), height=260,
                          font_family="Malgun Gothic", title_font_size=13)
        fig.update_xaxes(gridcolor="#EEF1F6"); fig.update_yaxes(gridcolor="#EEF1F6")
        ch1.plotly_chart(fig, use_container_width=True)

    # ECO 영업이익 — 결산 기준 (pl_monthly, KRW)
    df_eco_pl = df_pl[df_pl["entity_id"] == "ECO"].copy() if not df_pl.empty else pd.DataFrame()
    if not df_eco_pl.empty:
        df_eco_pl["op_m"] = df_eco_pl["op_income"] / 1e6
        fig2 = px.bar(df_eco_pl, x="period", y="op_m",
                      color_discrete_sequence=["#2A7A4B"],
                      title="ECO 월간 영업이익 (결산 기준 · KRW)",
                      labels={"op_m": "영업이익 (백만원)", "period": "기간"})
        fig2.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                           margin=dict(l=0, r=0, t=36, b=0), height=260,
                           font_family="Malgun Gothic", title_font_size=13)
        fig2.update_yaxes(gridcolor="#EEF1F6")
        fig2.update_xaxes(gridcolor="#EEF1F6")
        ch2.plotly_chart(fig2, use_container_width=True)
    else:
        ch2.info("ECO 결산 P&L 없음 — pl_loader.py 실행 필요")

    # LVP P&L 섹션 (PLN, 별도 단위)
    df_lvp_pl = df_pl[df_pl["entity_id"] == "LVP"].copy() if not df_pl.empty else pd.DataFrame()
    if not df_lvp_pl.empty:
        st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.2rem">LVP Poland P&L (결산 기준 · PLN)</div>',
                    unsafe_allow_html=True)
        lv1, lv2 = st.columns(2)
        df_lvp_pl["rev_k"]  = df_lvp_pl["revenue"] / 1e3
        df_lvp_pl["op_k"]   = df_lvp_pl["op_income"] / 1e3
        fig_lv1 = px.bar(df_lvp_pl, x="period", y="rev_k",
                         color_discrete_sequence=["#1B3A6B"],
                         title="LVP 월간 매출 (PLN)",
                         labels={"rev_k": "매출 (천 PLN)", "period": "기간"})
        fig_lv1.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                              margin=dict(l=0, r=0, t=36, b=0), height=240,
                              font_family="Malgun Gothic", title_font_size=13)
        fig_lv1.update_yaxes(gridcolor="#EEF1F6"); fig_lv1.update_xaxes(gridcolor="#EEF1F6")
        lv1.plotly_chart(fig_lv1, use_container_width=True)

        fig_lv2 = px.bar(df_lvp_pl, x="period", y="op_k",
                         color_discrete_sequence=["#E85C2C"],
                         title="LVP 월간 영업이익 (PLN)",
                         labels={"op_k": "영업이익 (천 PLN)", "period": "기간"})
        fig_lv2.add_hline(y=0, line_dash="dot", line_color="#888")
        fig_lv2.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                              margin=dict(l=0, r=0, t=36, b=0), height=240,
                              font_family="Malgun Gothic", title_font_size=13)
        fig_lv2.update_yaxes(gridcolor="#EEF1F6"); fig_lv2.update_xaxes(gridcolor="#EEF1F6")
        lv2.plotly_chart(fig_lv2, use_container_width=True)

    st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.5rem">상세 데이터</div>', unsafe_allow_html=True)
    rows = ""
    for _, r in fdf.iterrows():
        rows += f"""<tr>
            <td class="c">{r['period']}</td>
            <td class="c">{r['entity_region'] or '-'}</td>
            <td>{r['item_cat'] or '-'}</td>
            <td>{r['mid_cat'] or '-'}</td>
            <td>{str(r['sub_cat'] or '-')[:30]}</td>
            <td class="r">{fmt(r.get('qty'))}</td>
            <td class="r">{fmt(r.get('rev_plan'))}</td>
            <td class="r" style="font-weight:600">{fmt(r.get('rev_actual'))}</td>
            <td class="c">{fmt(r.get('achieve_rate'),pct=True)}</td>
            <td class="r">{fmt(r.get('cost_actual'))}</td>
            <td class="c" style="color:#1B7A4B;font-weight:600">{fmt(r.get('profit_rate'),pct=True)}</td>
        </tr>"""
    st.markdown(f"""<div class="erp-wrap" style="max-height:380px">
    <table class="erp-t"><thead><tr>
        <th>기간</th><th>법인</th><th>아이템</th><th>중분류</th><th>소분류</th>
        <th>납품량</th><th>매출계획</th><th>매출실적</th><th>달성률</th><th>매입원가</th><th>이익률</th>
    </tr></thead><tbody>{rows}</tbody></table></div>""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════
# TAB 3 : 채권 / 채무
# ════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown('<div class="sec-h">채권 / 채무</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-sub">AR (미수금) · AP (미지급금)</div>', unsafe_allow_html=True)

    with st.expander("📁 데이터 출처 및 구성 방식", expanded=False):
        st.markdown("""
**현재 표시 데이터 — GL 2xxx 계정 집계 (임시)**

| 소스 | 파일 | 상태 |
|------|------|------|
| Symfonia GL 내보내기 | [GL] AJ Logisvalue 2022-2026.xlsx | ✅ 적재됨 |
| Symfonia GL 내보내기 | [GL] AJ ECO 2023-2026.xlsx | ✅ 적재됨 |

- **계정 범위**: 2xxx (채권채무 settlement 계정 전체)
- **주요 계정**: 232/224 JANIK ANNA, WITHES POLAND (거래량 1위/2위), 253-xx AJ NETWORKS (내부거래)
- **표시값**: 차변(debit) - 대변(credit) 순잔액 (PLN)
- ⚠️ GL 집계이므로 인보이스 단위 미수/미지급 내역이 아님

**정식 채권채무 탭 활성화를 위해 필요한 파일**

| 파일명 패턴 | 법인 | 획득 방법 | 적재 후 표시 내용 |
|-------------|------|-----------|------------------|
| `DD.MM.YYYY_AR_AP(AJLogisValue).xlsx` | LVP | 회계법인 제출 (매월) | 인보이스별 미수금·연령분석·D30/D60/D90 |
| `DDMMYYYY_AR_AP(ECO).xlsx` | ECO | 회계법인 제출 (매월) | 인보이스별 미지급금·연체일수 |

현재 최신본: LVP `16.06.2026`, ECO `01.06.2026` → LVP_Cash_Forecast_v4에 반영됨, DB 미적재
        """)

    # ── 데이터 로드 ──
    df_ar = load("""
        SELECT ar.entity_id, ar.invoice_no, vm.vendor_name_std AS customer,
               ar.issue_date, ar.due_date, ar.amount_pln, ar.currency,
               ar.status, ar.age_bucket, ar.source_file
        FROM ar_master ar
        JOIN vendor_master vm ON ar.vendor_id = vm.vendor_id
        ORDER BY ar.issue_date DESC
    """)
    df_ap = load("""
        SELECT ap.entity_id, ap.invoice_no, vm.vendor_name_std AS customer,
               ap.issue_date, ap.due_date, ap.amount_pln, ap.currency,
               ap.status, ap.age_bucket, ap.source_file
        FROM ap_master ap
        JOIN vendor_master vm ON ap.vendor_id = vm.vendor_id
        ORDER BY ap.issue_date DESC
    """)

    def _ar_ap_section(entity_id, label, ar_color):
        e_ar = df_ar[df_ar["entity_id"] == entity_id]
        e_ap = df_ap[df_ap["entity_id"] == entity_id]

        ar_open_pln = e_ar[e_ar["status"]=="N"]["amount_pln"].sum()
        ap_open_pln = e_ap[e_ap["status"]=="N"]["amount_pln"].sum()
        ar_open_cnt = (e_ar["status"]=="N").sum()
        ap_open_cnt = (e_ap["status"]=="N").sum()

        st.markdown(f"""
        <div class="m-row">
            <div class="m-card o">
                <div class="m-label">미수금 (AR 미결)</div>
                <div class="m-val">{ar_open_pln:,.0f}</div>
                <div class="m-sub">PLN · {ar_open_cnt}건</div>
            </div>
            <div class="m-card p">
                <div class="m-label">미지급금 (AP 미결)</div>
                <div class="m-val">{ap_open_pln:,.0f}</div>
                <div class="m-sub">PLN · {ap_open_cnt}건</div>
            </div>
            <div class="m-card g">
                <div class="m-label">AR 전체</div>
                <div class="m-val">{len(e_ar)}</div>
                <div class="m-sub">완료 {(e_ar['status']=='Y').sum()} / 미결 {ar_open_cnt}</div>
            </div>
            <div class="m-card">
                <div class="m-label">AP 전체</div>
                <div class="m-val">{len(e_ap)}</div>
                <div class="m-sub">완료 {(e_ap['status']=='Y').sum()} / 미결 {ap_open_cnt}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        ch1, ch2 = st.columns(2)

        ar_o = e_ar[e_ar["status"]=="N"]
        if not ar_o.empty:
            age_agg = ar_o.groupby("age_bucket")["amount_pln"].sum().reset_index()
            bucket_order = ["current","D30","D60","D90","D90+"]
            age_agg["age_bucket"] = pd.Categorical(age_agg["age_bucket"], categories=bucket_order, ordered=True)
            age_agg = age_agg.sort_values("age_bucket")
            fig_age = px.bar(age_agg, x="age_bucket", y="amount_pln",
                             title=f"{label} 미수금 연령 분석",
                             labels={"amount_pln":"금액 PLN","age_bucket":"연령구간"})
            fig_age.update_traces(marker_color=ar_color)
            fig_age.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                                  margin=dict(l=0,r=0,t=36,b=0), height=240,
                                  font_family="Malgun Gothic", title_font_size=13)
            fig_age.update_xaxes(gridcolor="#EEF1F6"); fig_age.update_yaxes(gridcolor="#EEF1F6")
            ch1.plotly_chart(fig_age, use_container_width=True)

        ap_o = e_ap[e_ap["status"]=="N"]
        if not ap_o.empty:
            ap_cust = ap_o.groupby("customer")["amount_pln"].sum().reset_index().sort_values("amount_pln", ascending=False)
            fig_ap = px.bar(ap_cust, x="customer", y="amount_pln",
                            title=f"{label} 미지급금 거래처별",
                            labels={"amount_pln":"금액 PLN","customer":"거래처"})
            fig_ap.update_traces(marker_color="#E85C2C")
            fig_ap.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                                 margin=dict(l=0,r=0,t=36,b=0), height=240,
                                 font_family="Malgun Gothic", title_font_size=13)
            fig_ap.update_xaxes(gridcolor="#EEF1F6"); fig_ap.update_yaxes(gridcolor="#EEF1F6")
            ch2.plotly_chart(fig_ap, use_container_width=True)

        def _tbl(df_t, status_label_y, status_label_n, status_color_n):
            rows = "".join(f"""<tr>
                <td>{r['invoice_no']}</td>
                <td>{r['customer'] or '-'}</td>
                <td class="c">{r['issue_date'] or '-'}</td>
                <td class="c">{r['due_date'] or '-'}</td>
                <td class="r" style="font-weight:600">{r['amount_pln']:,.0f}</td>
                <td class="c">{r['currency']}</td>
                <td class="c" style="color:{'#1B7A4B' if r['status']=='Y' else status_color_n};font-weight:600">{'완료' if r['status']=='Y' else status_label_n}</td>
                <td class="c">{r['age_bucket'] or '-'}</td>
            </tr>""" for _, r in df_t.iterrows())
            return f"""<div class="erp-wrap" style="max-height:320px">
            <table class="erp-t"><thead><tr>
                <th>인보이스</th><th>거래처</th><th>발행일</th><th>만기일</th>
                <th>금액(PLN)</th><th>통화</th><th>상태</th><th>연령</th>
            </tr></thead><tbody>{rows}</tbody></table></div>"""

        t_ar_tab, t_ap_tab = st.tabs(["AR (미수금)", "AP (미지급금)"])
        with t_ar_tab:
            st.markdown(_tbl(e_ar, "완료", "미수", "#CC2222"), unsafe_allow_html=True)
        with t_ap_tab:
            st.markdown(_tbl(e_ap, "완료", "미지급", "#E85C2C"), unsafe_allow_html=True)

    ent_lvp, ent_eco = st.tabs(["AJ LogisValue (LVP)", "AJ ECO (ECO)"])
    with ent_lvp:
        _ar_ap_section("LVP", "LVP", "#1B3A6B")
    with ent_eco:
        _ar_ap_section("ECO", "ECO", "#2A7A4B")


# ════════════════════════════════════════════════════════════════════════
# TAB 4 : 자금
# ════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown('<div class="sec-h">자금 현황</div>', unsafe_allow_html=True)

    with st.expander("📁 데이터 출처 및 구성 방식", expanded=False):
        st.markdown("""
**소스: 자금주보 (회계법인 제출 — 주간 기준)**

| 법인 | 파일 | 기간 | 은행 |
|------|------|------|------|
| LVP | (AJ LogisValue Poland) 자금주보(2026_06_12).xlsx | 2026-01~2026-06-12 | PKO BANK · CITI BANK |
| ECO | (AJ ECO SOLUTIONS) 자금주보(2026_06_12).xlsx | 2021-02~2026-06-12 | Bank Millennium |

- 각 시트 = 기준일 잔액 스냅샷 (이월잔액 기준)
- 거래 상세 (LVP): 별도 은행명세서 bank_txn 참조
        """)

    CUR_LABELS = {"PLN": "PLN 운영", "VAT": "PLN VAT", "EUR": "EUR", "USD": "USD"}

    def _fund_snapshot_section(df_s, df_txn_bank, key_prefix):
        """Render balance trend + optional transaction detail for one bank."""
        if df_s.empty:
            st.info("fund_snapshot 데이터 없음")
            return

        # ── 최신 잔액 카드 ──
        latest_date = df_s["report_date"].max()
        df_latest = df_s[df_s["report_date"] == latest_date]
        cards_html = ""
        for _, r in df_latest.sort_values("currency").iterrows():
            bal = r["balance_close"]
            bal_str = f"{bal:,.2f}" if bal is not None else "-"
            cur_label = CUR_LABELS.get(r["currency"], r["currency"])
            cards_html += f"""<div class="m-card" style="min-width:150px">
                <div class="m-label">{cur_label}</div>
                <div class="m-val" style="font-size:18px">{bal_str}</div>
                <div class="m-sub">{latest_date} 기준</div>
            </div>"""
        st.markdown(f'<div class="m-row">{cards_html}</div>', unsafe_allow_html=True)

        # ── 통화 선택 + 연도 필터 ──
        f1, f2 = st.columns(2)
        curs = sorted(df_s["currency"].unique())
        sel_cur = f1.selectbox("통화/계좌", curs, key=f"sc_{key_prefix}")
        years = sorted(df_s["report_date"].str[:4].unique(), reverse=True)
        sel_year = f2.multiselect("연도", years, default=years[:1], key=f"sy_{key_prefix}")

        df_cur = df_s[df_s["currency"] == sel_cur].sort_values("report_date")
        if sel_year:
            df_cur = df_cur[df_cur["report_date"].str[:4].isin(sel_year)]

        # ── 잔액 추이 (line) + 입출금 (bar) ──
        ch_a, ch_b = st.columns(2)
        if not df_cur.empty:
            fig_bal = px.line(df_cur, x="report_date", y="balance_close",
                              title=f"{sel_cur} 잔액 추이",
                              labels={"balance_close": "잔액", "report_date": "기준일"},
                              markers=True)
            fig_bal.update_traces(line_color="#1B3A6B", marker_color="#1B3A6B")
            fig_bal.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                                  margin=dict(l=0, r=0, t=36, b=0), height=280,
                                  font_family="Malgun Gothic", title_font_size=13)
            fig_bal.update_xaxes(gridcolor="#EEF1F6")
            fig_bal.update_yaxes(gridcolor="#EEF1F6")
            ch_a.plotly_chart(fig_bal, use_container_width=True)

            df_flow = df_cur[["report_date", "amount_in", "amount_out"]].copy()
            df_flow = df_flow.melt(id_vars="report_date",
                                   value_vars=["amount_in", "amount_out"],
                                   var_name="type", value_name="amount")
            df_flow["type"] = df_flow["type"].map({"amount_in": "입금", "amount_out": "출금"})
            fig_flow = px.bar(df_flow, x="report_date", y="amount", color="type",
                              barmode="group",
                              title=f"{sel_cur} 기간 입출금",
                              color_discrete_map={"입금": "#2A7A4B", "출금": "#E85C2C"},
                              labels={"amount": "금액", "report_date": "기준일", "type": ""})
            fig_flow.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                                   legend=dict(orientation="h", y=1.08, font=dict(size=11)),
                                   margin=dict(l=0, r=0, t=36, b=0), height=280,
                                   font_family="Malgun Gothic", title_font_size=13)
            fig_flow.update_xaxes(gridcolor="#EEF1F6")
            fig_flow.update_yaxes(gridcolor="#EEF1F6")
            ch_b.plotly_chart(fig_flow, use_container_width=True)

        # ── 스냅샷 테이블 ──
        st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.5rem">잔액 스냅샷</div>',
                    unsafe_allow_html=True)
        snap_rows = ""
        for _, r in df_cur.sort_values("report_date", ascending=False).iterrows():
            b_open = fmt(r.get("balance_open"))
            b_in   = f"+{r['amount_in']:,.2f}" if r.get("amount_in") else "-"
            b_out  = f"-{r['amount_out']:,.2f}" if r.get("amount_out") else "-"
            b_cls  = f"{r['balance_close']:,.2f}" if r.get("balance_close") is not None else "-"
            snap_rows += f"""<tr>
                <td class="c">{r['report_date']}</td>
                <td class="r">{b_open}</td>
                <td class="r" style="color:#1B7A4B">{b_in}</td>
                <td class="r" style="color:#CC2222">{b_out}</td>
                <td class="r" style="font-weight:600">{b_cls}</td>
                <td class="r">{fmt(r.get('fx_rate'))}</td>
            </tr>"""
        st.markdown(f"""<div class="erp-wrap" style="max-height:360px">
        <table class="erp-t"><thead><tr>
            <th>기준일</th><th>전기잔액</th><th>입금</th><th>출금</th>
            <th>이월잔액</th><th>환율</th>
        </tr></thead><tbody>{snap_rows}</tbody></table></div>""", unsafe_allow_html=True)

        # ── 은행명세 거래 상세 (LVP만, 접기) ──
        if df_txn_bank is not None and not df_txn_bank.empty:
            with st.expander(f"은행명세 거래 상세 ({sel_cur} · bank_txn)", expanded=False):
                df_td = df_txn_bank[df_txn_bank["currency"] == sel_cur].copy()
                if sel_year:
                    df_td = df_td[df_td["txn_date"].str[:4].isin(sel_year)]
                df_td = df_td.sort_values("txn_date", ascending=False).head(200)
                txn_rows = ""
                for _, r in df_td.iterrows():
                    amt = r["amount"]
                    col = "#1B7A4B" if amt > 0 else "#CC2222"
                    amt_str = f"+{amt:,.2f}" if amt > 0 else f"{amt:,.2f}"
                    txn_rows += f"""<tr>
                        <td class="c">{r['txn_date']}</td>
                        <td class="r" style="color:{col};font-weight:600">{amt_str}</td>
                        <td class="r">{fmt(r.get('balance_end'))}</td>
                        <td>{str(r.get('txn_type') or '')[:30]}</td>
                        <td>{str(r.get('counterpart') or '')[:40]}</td>
                        <td style="color:#999;font-size:12px">{str(r.get('description') or '')[:60]}</td>
                    </tr>"""
                st.markdown(f"""<div class="erp-wrap" style="max-height:360px">
                <table class="erp-t"><thead><tr>
                    <th>거래일</th><th>금액</th><th>잔액</th>
                    <th>거래유형</th><th>상대방</th><th>적요</th>
                </tr></thead><tbody>{txn_rows}</tbody></table></div>""", unsafe_allow_html=True)
                st.caption(f"최근 200건 · 전체 {len(df_txn_bank[df_txn_bank['currency']==sel_cur]):,}건")

    # ── 데이터 로드 ──
    df_snap = load("""
        SELECT entity_id, report_date, bank_name, currency, account_no,
               balance_open, amount_in, amount_out, balance_close, fx_rate
        FROM fund_snapshot
        ORDER BY entity_id, bank_name, currency, report_date
    """)
    df_txn = load("""
        SELECT entity_id, bank_name, account_no, txn_date,
               amount, currency, balance_end, txn_type, description, counterpart
        FROM bank_txn WHERE entity_id='LVP'
        ORDER BY txn_date DESC
    """)

    if df_snap.empty:
        st.markdown('<div class="need-box"><strong>fund_snapshot 없음</strong> — cashplan_loader.py 실행 필요</div>',
                    unsafe_allow_html=True)
    else:
        ent_lvp, ent_eco = st.tabs(["AJ LogisValue (LVP)", "AJ ECO (ECO)"])

        with ent_eco:
            _fund_snapshot_section(
                df_snap[df_snap["entity_id"] == "ECO"].copy(),
                None, "eco"
            )

        with ent_lvp:
            df_lvp_snap = df_snap[df_snap["entity_id"] == "LVP"]
            bk_pko, bk_citi = st.tabs(["PKO BANK", "CITI BANK"])
            with bk_pko:
                _fund_snapshot_section(
                    df_lvp_snap[df_lvp_snap["bank_name"] == "PKO BANK"].copy(),
                    df_txn[df_txn["bank_name"] == "PKO"].copy() if not df_txn.empty else None,
                    "lvp_pko"
                )
            with bk_citi:
                _fund_snapshot_section(
                    df_lvp_snap[df_lvp_snap["bank_name"] == "CITI BANK"].copy(),
                    df_txn[df_txn["bank_name"] == "CITI"].copy() if not df_txn.empty else None,
                    "lvp_citi"
                )


# ════════════════════════════════════════════════════════════════════════
# TAB 5 : 세무
# ════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown('<div class="sec-h">세무</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-sub">VAT · CIT · ZUS 납부일정</div>', unsafe_allow_html=True)

    with st.expander("📁 데이터 출처 및 구성 방식", expanded=False):
        st.markdown("""
**현재 표시 데이터 — 납부 일정 참고표 (수기)**

- 실제 신고·납부 이력 없음. 폴란드 세법 기준 일정만 안내

**정식 세무 탭 활성화를 위해 필요한 정보/파일**

| 항목 | 현황 | 필요 액션 |
|------|------|-----------|
| VAT 세율 | 298/26/ZAKUP 코드 13.3% **미확정** (is_pending=1) | 회계법인에 세율 확인 요청 |
| CIT 산정방식 | 미결 — 월간 선급 vs 연말 확정 | 회계법인 협의 |
| VAT 신고내역 | 미확보 | Saldeo 또는 JPK_V7 파일 |
| ZUS 납부내역 | GL 223-xx JANIK ANNA 계정 관련 | 회계법인 ZUS 정산서 |
| PIT-4R | 미확보 | 회계법인 원천징수 합계표 |

**GL에서 파악 가능한 세금 관련 계정 (Symfonia)**
- `298-xx` — VAT 부채 계정
- `490` — 매출원가 (WITHES POLAND 7,438건)
- `223-51~53` — JANIK ANNA 급여 정산 (ZUS 관련)
        """)

    st.markdown("""
    <div class="need-box">
        <strong>⚠️ 이 탭을 활성화하려면 아래 정보가 필요합니다</strong>
        <ul>
            <li><strong>VAT 세율 확정</strong> — 현재 298/26/ZAKUP 코드 13.3% 미결 (Phase 2)</li>
            <li><strong>CIT 산정방식</strong> — 월간 선급법 vs 연말 확정 방식 결정 필요</li>
            <li><strong>VAT 신고내역</strong> — Saldeo 또는 회계법인 VAT 파일</li>
            <li><strong>ZUS 납부내역</strong> — 급여 관련 사회보험료</li>
        </ul>
    </div>
    """, unsafe_allow_html=True)

    # 세금 납부 일정 (수기 안내)
    st.markdown('<div class="sec-h" style="font-size:14px;">폴란드 주요 납부 일정 (참고)</div>', unsafe_allow_html=True)
    tax_rows = [
        ("VAT", "월1회", "매월 25일", "JPK_V7 신고 + 납부"),
        ("CIT 선납", "월1회", "매월 20일", "법인세 월간 선급 (방식 미정)"),
        ("ZUS", "월1회", "매월 15일", "사회보험료 (JANIK ANNA 계정 관련)"),
        ("CIT 확정", "연1회", "3월 31일", "전년도 법인세 확정신고"),
        ("PIT-4R", "연1회", "1월 31일", "원천징수 연간 합계"),
    ]
    tax_html = "".join(f"""<tr>
        <td style="font-weight:600">{t}</td><td class="c">{f}</td>
        <td class="c">{d}</td><td>{n}</td>
    </tr>""" for t,f,d,n in tax_rows)
    st.markdown(f"""<div class="erp-wrap">
    <table class="erp-t"><thead><tr>
        <th>세목</th><th>빈도</th><th>기한</th><th>비고</th>
    </tr></thead><tbody>{tax_html}</tbody></table></div>""", unsafe_allow_html=True)

    st.markdown('<br><div class="info-box">실제 납부 이력은 Saldeo 또는 회계법인 파일 확보 후 자동 적재 예정입니다.</div>',
                unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════
# TAB 1 : 업무 가이드
# ════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown('<div class="sec-h">업무 가이드</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-sub">AJ LogisValue Poland (LVP) · AJ ECO Solutions (ECO) · 2026-06-15 기준</div>',
                unsafe_allow_html=True)

    # ── 서브탭 ──────────────────────────────────────────────────────────
    g1, g2, g3, g4, g5 = st.tabs([
        "월간 업무 스케줄",
        "세금·결산",
        "시스템·연락처",
        "Saldeo 계정코드",
        "미결·리스크",
    ])

    # ────────────────────────────────────────────────────────────────────
    # G1 : 월간 업무 스케줄
    # ────────────────────────────────────────────────────────────────────
    with g1:
        st.markdown('<div class="sec-h" style="font-size:15px">월간 업무 캘린더 (LVP · ECO 공통)</div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="sec-sub">매월 이 순서대로 진행. 완료 체크 후 다음 단계로.</div>', unsafe_allow_html=True)

        # 매일·매주 카드
        st.markdown("""
        <div class="m-row">
            <div class="m-card" style="border-top-color:#1B3A6B;flex:1;min-width:200px">
                <div class="m-label">매일 (영업일마다)</div>
                <div style="font-size:13px;margin-top:6px;line-height:1.8">
                    <b>① 자금일보 작성·품의</b><br>
                    밀레니엄·시티·PKO 3개 계좌 잔액·이체내역 정리 →<br>
                    잔액확인증 첨부 → e-approval 품의<br><br>
                    <b>② 지출 인보이스 처리</b><br>
                    인보이스 수령 즉시 품의 → Saldeo 업로드 →<br>
                    <span style="color:#CC2222;font-weight:600">지급기한 절대 엄수</span>
                </div>
            </div>
            <div class="m-card" style="border-top-color:#2A7A4B;flex:1;min-width:200px">
                <div class="m-label">매주 금요일</div>
                <div style="font-size:13px;margin-top:6px;line-height:1.8">
                    <b>매출·매입 주간 마감</b><br>
                    거래처 주간 공급내역 확인 →<br>
                    Saldeo 인보이스 발행 →<br>
                    거래처 메일 송부
                </div>
            </div>
            <div class="m-card" style="border-top-color:#E85C2C;flex:1;min-width:200px">
                <div class="m-label">비정기 (발생 시)</div>
                <div style="font-size:13px;margin-top:6px;line-height:1.8">
                    <b>보너스 지급</b>: 본사협의 → SPS양식 → BRK → payroll → 품의(공람 必)<br><br>
                    <b>MRO 공급</b>: 구매요청 → 업체선정 → PO → 발주 → 인보이싱<br><br>
                    <b>채용</b>: 공고 → 면접 → 계약·등록 → 출근(LUXMED·SHELL카드) → 회계법인 신고
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.5rem">월중 고정일 업무</div>',
                    unsafe_allow_html=True)

        cal_data = [
            ("1일",      "월초 결산·발행 집중",
             "인보이스 발행 (WITHES·AJ ECO 창고임대료, 영업매출 — 서브원·솔브레인) → 은행 월간내역 TIAS 전달",
             "#1B3A6B"),
            ("2일",      "정기 품의",
             "인보이스 발행·결산 은행내역 정리 → 카드내역·창고임대료·회계법인·법무법인 수수료 품의 → 쉘카드·매입대금 품의",
             "#1B3A6B"),
            ("6일",      "품의",
             "매출증빙 확인 → 손익자료 수신 → 주거지임대료·복합기 품의",
             "#1B3A6B"),
            ("9일",      "발행·품의",
             "영업매출 발행 → 전략과제·손익 발송 → 쉘카드·매입대금 품의",
             "#1B3A6B"),
            ("11일",     "세금 품의",
             "자녀교육비 품의 → 세금 품의 (VAT · ZUS · PIT)",
             "#E8A020"),
            ("16일",     "발행·세금 품의",
             "영업매출 발행 → 쉘카드·법인차량·정수기·인터넷·매입대금 품의 → 세금 품의",
             "#E8A020"),
            ("21일",     "품의",
             "LUXMED 품의 → 세금 품의",
             "#E8A020"),
            ("23일",     "발행·품의",
             "영업매출 발행 → 쉘카드·매입대금 품의",
             "#1B3A6B"),
            ("24일",     "급여 준비",
             "BRK에서 payroll 수령 (급여 지급 전날) → 내용 검토. 달러 지급자도 ZUS를 위한 PLN payroll 있음",
             "#5B3EA8"),
            ("25일",     "급여 이체",
             "급여 품의 (공람 — 허재원·우혜선 必) → 계약통화(USD/PLN) 이체 → 이체확인증 TIAS 전달",
             "#5B3EA8"),
            ("30일/월말","월말 마감",
             "영업매출 발행 → 쉘카드·매입대금 품의 → 주간 공급내역 확인 → 인보이스 발행 (월말 매출매입 최종 마감)",
             "#CC2222"),
            ("매월초",   "월 결산",
             "Saldeo 증빙 확인 → 월 계좌상세 TIAS 전달 → BS/PL 수령 → 본사양식 변환 → 경영관리·재무팀 제출",
             "#2A7A4B"),
            ("반기",     "CI수수료 납부",
             "반기 수수료 + 원천세 확인 → TIAS 신고 → 지급 → 원천세 납부 → Saldeo 등록",
             "#888"),
            ("연 1회",   "외부감사",
             "서류 준비 (회계법인·법무법인·자체) → 보드멤버 서명·법인장 전자서명 (원본 제출 — 사전 준비 必)",
             "#888"),
        ]
        rows = "".join(f"""<tr>
            <td class="c" style="font-weight:700;color:{c};white-space:nowrap">{d}</td>
            <td style="font-weight:600;white-space:nowrap">{t}</td>
            <td style="font-size:13px">{g}</td>
        </tr>""" for d, t, g, c in cal_data)
        st.markdown(f"""<div class="erp-wrap">
        <table class="erp-t"><thead><tr>
            <th style="width:80px">일자</th><th style="width:140px">업무</th><th>가이드</th>
        </tr></thead><tbody>{rows}</tbody></table></div>""", unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────────────
    # G2 : 세금·결산
    # ────────────────────────────────────────────────────────────────────
    with g2:
        st.markdown('<div class="sec-h" style="font-size:15px">세금·결산 가이드</div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="info-box">기한은 잠정값 — 현지 회계법인(TIAS / SPS) 확인 후 확정. 가산세 위험이 있으므로 D-7 사전 점검 필수.</div>
        """, unsafe_allow_html=True)

        tax_detail = [
            ("ZUS",
             "사회보장 분담금",
             "매월 중순 (지급월 익월)",
             "BRK payroll 합계",
             "LVP: 10 6000…7190 6517<br>ECO: 33 6000…6162 1581",
             "One-time transfer. NIP 입력, Title: SKLADKI-월/년도. VAT 계좌에서 자동 인출",
             "#1B3A6B"),
            ("PIT (PIT-4)",
             "급여 원천징수",
             "매월 익월 납부",
             "BRK payroll 원천세액",
             "LVP: 11 1010…9065 1700<br>ECO: 80 1010…6215 8100",
             "Tax transfer → PIT-4. NIP 입력. VAT계좌 자동인출 (부족 시 PLN 주계좌). micro-account 송금",
             "#1B7A4B"),
            ("VAT",
             "부가가치세",
             "매월 25일 전후 (익월 신고·납부)",
             "Saldeo 매출VAT - 매입VAT",
             "PIT와 동일 micro-account",
             "매출VAT > 매입VAT → 납부. 매입 초과(음수) → 익월 유예 가능. Tax transfer → VAT 유형",
             "#E8A020"),
            ("CIT",
             "법인세",
             "연/예납 (방식 확인 필요)",
             "(현지 회계법인 확인)",
             "(확인 필요)",
             "산정방식·기한 현지 회계법인 안내에 따름 — 미확정 미결항목",
             "#888"),
            ("CI수수료",
             "브랜드가치 수수료",
             "월 적립 + 반기 납부",
             "월매출 × 0.3%",
             "본사 지정 계좌",
             "월 재무제표 매출 기준 0.3% 미지급비용 반영 → 반기 수수료 지급 후 원천세 납부 → Saldeo 등록",
             "#5B3EA8"),
        ]
        for tax, desc, timing, calc, acct, note, color in tax_detail:
            st.markdown(f"""
            <div style="background:white;border:1px solid #DDE3EE;border-left:4px solid {color};
                        border-radius:6px;padding:12px 16px;margin-bottom:10px">
                <div style="display:flex;gap:12px;align-items:baseline;flex-wrap:wrap">
                    <span style="font-size:16px;font-weight:700;color:{color}">{tax}</span>
                    <span style="font-size:13px;color:#555">{desc}</span>
                    <span style="margin-left:auto;font-size:12px;background:#EBF0F8;
                                 padding:2px 8px;border-radius:12px;color:#1B2D4F;font-weight:600">
                        {timing}
                    </span>
                </div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px;font-size:13px">
                    <div><span style="color:#888">산정식:</span> <b>{calc}</b></div>
                    <div><span style="color:#888">납부계좌:</span> {acct}</div>
                </div>
                <div style="font-size:12px;color:#666;margin-top:6px;border-top:1px solid #EEF1F6;
                            padding-top:6px">{note}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.5rem">VAT 세율 기준</div>',
                    unsafe_allow_html=True)
        vat_rows = [
            ("23%", "표준", "일반 재화·용역 (대부분의 거래)"),
            ("8%",  "경감", "일부 품목 — 현지 규정 확인 필요"),
            ("5%",  "경감", "일부 품목 — 현지 규정 확인 필요"),
            ("0%",  "영세", "수출·EU 역내공급 등 (요건 충족 시)"),
            ("13.3% 등", "⚠️ 미결", "비표준 — 298/26/ZAKUP 사례. 회계법인 확인 전까지 정상 집계 제외"),
        ]
        vr = "".join(f"""<tr>
            <td style="font-weight:700;color:{'#CC2222' if '미결' in t else '#1B2D4F'}">{r}</td>
            <td class="c">{t}</td><td>{d}</td>
        </tr>""" for r, t, d in vat_rows)
        st.markdown(f"""<div class="erp-wrap">
        <table class="erp-t"><thead><tr><th>세율</th><th>구분</th><th>적용 대상</th></tr></thead>
        <tbody>{vr}</tbody></table></div>""", unsafe_allow_html=True)

        st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.8rem">월 결산 프로세스</div>',
                    unsafe_allow_html=True)
        steps = [
            ("1", "Saldeo 증빙 확인", "월중 등록된 매출·비용 인보이스 누락 없는지 전수 확인"),
            ("2", "월 계좌 상세 TIAS 전달", "각 은행 계좌 월간 거래 명세서 → 회계법인(TIAS) 이메일 전달"),
            ("3", "BS / PL 수령", "TIAS에서 시산표(Symfonia) → BS(재무상태표) / PL(손익계산서) 작성 후 수신"),
            ("4", "본사양식 변환", "폴란드 계정 → K-IFRS 그룹 계정 매핑 후 본사 양식으로 변환"),
            ("5", "경영관리·재무팀 제출", "변환된 월 결산 자료 → 본사 경영관리팀 및 재무팀 제출"),
        ]
        sr = "".join(f"""<tr>
            <td class="c" style="font-weight:700;color:#1B3A6B">{n}</td>
            <td style="font-weight:600">{t}</td>
            <td style="font-size:13px">{d}</td>
        </tr>""" for n, t, d in steps)
        st.markdown(f"""<div class="erp-wrap">
        <table class="erp-t"><thead><tr><th style="width:40px">#</th><th>단계</th><th>상세</th></tr></thead>
        <tbody>{sr}</tbody></table></div>""", unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────────────
    # G3 : 시스템·연락처
    # ────────────────────────────────────────────────────────────────────
    with g3:
        sc1, sc2 = st.columns(2)

        with sc1:
            st.markdown('<div class="sec-h" style="font-size:14px">시스템 로그인</div>', unsafe_allow_html=True)
            sys_data = [
                ("Saldeo 매출 (LVP)", "매출 인보이스 등록", "saldeo.brainshare.pl", "AJPOLSKA"),
                ("Saldeo 비용 (LVP)", "비용 인보이스 등록", "saldeo.brainshare.pl", "AJPOLSKA1"),
                ("Saldeo 매출 (ECO)", "ECO 매출", "saldeo.brainshare.pl", "AJECOSOLUTIONS"),
                ("Saldeo 비용 (ECO)", "ECO 비용", "saldeo.brainshare.pl", "AJECOSOLUTIONS1"),
                ("ServeOne", "MRO 벤더몰 구매", "mall.serveone.eu", "V448079"),
                ("iPKO biznes (LVP)", "LVP 자금이체 — PKO", "ipkobiznes.pl", "3794404"),
                ("Millennium (ECO)", "ECO 자금이체", "bankmillennium.pl", "71091433"),
            ]
            sys_rows = "".join(f"""<tr>
                <td style="font-weight:600;font-size:12px">{s}</td>
                <td style="font-size:12px;color:#555">{u}</td>
                <td class="c" style="font-size:12px;color:#888">{i}</td>
            </tr>""" for s, u, _, i in sys_data)
            st.markdown(f"""<div class="erp-wrap">
            <table class="erp-t"><thead><tr>
                <th>시스템</th><th>용도</th><th>ID</th>
            </tr></thead><tbody>{sys_rows}</tbody></table></div>""", unsafe_allow_html=True)
            st.markdown('<div class="info-box" style="font-size:12px;margin-top:8px">비밀번호·토큰은 별도 보안 도구에 보관. 이 화면에 표시 안 됨.</div>',
                        unsafe_allow_html=True)

            st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.8rem">정기 이체처</div>',
                        unsafe_allow_html=True)
            wire_data = [
                ("ZUS 분담금",  "ZUS micro-account",  "LVP 10 6000…7190 6517 / ECO 33 6000…6162 1581", "매월 중순"),
                ("PIT (원천세)","Tax micro-account",  "LVP 11 1010…9065 1700 / ECO 80 1010…6215 8100", "매월 익월"),
                ("VAT",        "Tax micro-account",  "PIT와 동일 계좌",                               "매월 25일"),
                ("창고임대료", "WITHES / MTL",        "WITHES 73 1160…7584 / MTL 66 1240…4762",        "WITHES 매주 / MTL 월말"),
                ("주유 (Shell)","SHELL",              "LVP 46 1030…3691 / ECO 20 1030…4256",           "매주"),
                ("의료보험",   "LUX MED",             "10 1240 6960 9886 0900 0026 7003",              "매월 20~25일"),
                ("회계·법무",  "TIAS / SPS",          "TIAS 33 1140…1001 / SPS 53 2530…0001",          "매월 5~10일"),
                ("렌터카",     "Prime Car",           "LVP 70 1440…1754 / ECO 75 1440…4768",           "매월말"),
            ]
            wr = "".join(f"""<tr>
                <td style="font-weight:600;font-size:12px">{t}</td>
                <td style="font-size:12px;color:#555">{r}</td>
                <td style="font-size:11px;color:#888">{a}</td>
                <td class="c" style="font-size:12px;color:#1B3A6B;white-space:nowrap">{d}</td>
            </tr>""" for t, r, a, d in wire_data)
            st.markdown(f"""<div class="erp-wrap">
            <table class="erp-t"><thead><tr>
                <th>항목</th><th>상대처</th><th>계좌(요약)</th><th>납부일</th>
            </tr></thead><tbody>{wr}</tbody></table></div>""", unsafe_allow_html=True)

        with sc2:
            st.markdown('<div class="sec-h" style="font-size:14px">내부 담당자</div>', unsafe_allow_html=True)
            internal = [
                ("Mr. Jun",          "자금·회계",   "자금일보·결산·세금·급여이체·품의 전담"),
                ("Mr. Darek",        "구매·영업",   "MRO 영업·벤더선정·발주"),
                ("Mr. Theo",         "물류·창고",   "입출고·WITHES 하역/배송"),
                ("Ms. Kasia",        "매입 인보이싱","매입 인보이스·Saldeo 등록"),
                ("Alona",            "소모품·재고", "재고확인·소모품 구매"),
                ("허재원 · 우혜선",  "본사 (공람)", "급여·자금 품의 공람 必"),
            ]
            ir = "".join(f"""<tr>
                <td style="font-weight:600;font-size:13px">{n}</td>
                <td class="c" style="font-size:12px;color:#1B3A6B">{r}</td>
                <td style="font-size:12px;color:#555">{d}</td>
            </tr>""" for n, r, d in internal)
            st.markdown(f"""<div class="erp-wrap">
            <table class="erp-t"><thead><tr>
                <th>담당자</th><th>역할</th><th>담당 업무</th>
            </tr></thead><tbody>{ir}</tbody></table></div>""", unsafe_allow_html=True)

            st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.8rem">외부 파트너 (핵심)</div>',
                        unsafe_allow_html=True)
            external = [
                ("TIAS",        "외주 회계법인",    "월결산·BS/PL 작성",
                 "office@tias.pl",
                 "LVP: Mariia Vinter / ECO: Bartłomiej Tatarko"),
                ("BRK (komex24)","외주 급여대행",   "payroll 산출·급여 명세",
                 "kadry@komex24.pl",
                 "Angelika Śledź"),
                ("SPS Tax & Law","외주 세무·법률",  "세금신고·법률자문·계약",
                 "d.czaplewska@spslaw.pl",
                 "Dominika Czaplewska"),
                ("Quatro Audit", "외부감사",        "연간 외부감사",
                 "mularczyk@audytquatro.pl",
                 "Elzbieta Mularczyk"),
                ("PKO Bank",    "LVP 주거래은행",   "자금이체·계좌관리",
                 "–",
                 "Krzysztof Starczewski"),
                ("Bank Millennium","ECO 거래은행",  "자금이체·계좌관리",
                 "MARIA.MANIAK@bankmillennium.pl",
                 "Maria Maniak"),
                ("Citi Bank",   "LVP CITI계좌",    "외화이체",
                 "–",
                 "Kun Song"),
            ]
            er = "".join(f"""<tr>
                <td style="font-weight:600;font-size:12px">{n}</td>
                <td style="font-size:12px;color:#1B3A6B">{r}</td>
                <td style="font-size:12px;color:#555">{f}</td>
                <td style="font-size:11px;color:#888">{p}</td>
            </tr>""" for n, r, _, f, p in external)
            st.markdown(f"""<div class="erp-wrap">
            <table class="erp-t"><thead><tr>
                <th>업체</th><th>역할</th><th>연락처</th><th>담당자</th>
            </tr></thead><tbody>{er}</tbody></table></div>""", unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────────────
    # G4 : Saldeo 계정코드
    # ────────────────────────────────────────────────────────────────────
    with g4:
        st.markdown('<div class="sec-h" style="font-size:15px">Saldeo 비용 계정코드 매핑</div>',
                    unsafe_allow_html=True)
        st.markdown("""
        <div class="info-box">Saldeo에 비용 인보이스 등록 시 아래 계정번호·Category를 정확히 입력.
        매핑 변경 시 영향범위(CI베이스·VAT·월결산)를 반드시 확인.</div>
        """, unsafe_allow_html=True)

        acct_data = [
            ("법인차량 렌트비 및 관련비용", "501-429-10", "Services connected with company car (9410050)"),
            ("주유비",                     "501-411-03", "Fuel (9410064)"),
            ("사무용품 구매",              "501-411-02", "Other materials (9410063)"),
            ("식음료 구매",                "501-411-02", "Other materials (9410063)"),
            ("통신비 (법인폰)",            "501-429-03", "Telecommunication and postal services (9409977)"),
            ("우편·택배비",               "501-429-08", "Postal services (9409966)"),
            ("택시·교통·주차비",          "501-426-01", "Transport (9410007)"),
            ("국내 출장비",               "501-466-01", "Domestic business trips (9409961)"),
            ("해외 출장비",               "(확인 필요)", "business trips"),
            ("LUXMED (의료보험)",          "501-468-02", "Personal insurance (9409990)"),
            ("숙소임대료",                "(확인 필요)", "employee benefit - house rental fee"),
            ("사무실임대료",              "501-429-02", "Rental services (9409976)"),
            ("접대비",                    "(확인 필요)", "Entertainment"),
            ("정수기",                    "501-429-99", "Other services (9410053)"),
            ("인터넷",                    "501-429-99", "Other services (9410053)"),
            ("청소",                      "501-429-99", "Other services (9410053)"),
            ("복합기",                    "501-429-99", "Other services (9410053)"),
            ("교육비",                    "501-469-88", "Other costs - nontaxable (9409327)"),
            ("회계·법무법인 수수료",      "501-429-07", "Legal and accounting services (9409982)"),
            ("매입비 (포장재료)",         "501-411-11", "Packaging materials (9409344)"),
            ("식대",                      "(확인 필요)", "employee benefit - meal"),
        ]
        ar = "".join(f"""<tr>
            <td style="font-size:13px">{i}</td>
            <td class="c" style="font-weight:600;font-size:13px;color:{'#CC2222' if '확인' in c else '#1B3A6B'}">{c}</td>
            <td style="font-size:12px;color:#555">{cat}</td>
        </tr>""" for i, c, cat in acct_data)
        st.markdown(f"""<div class="erp-wrap" style="max-height:480px">
        <table class="erp-t"><thead><tr>
            <th>비용 항목</th><th>계정번호</th><th>Saldeo Category</th>
        </tr></thead><tbody>{ar}</tbody></table></div>""", unsafe_allow_html=True)

        st.markdown("""
        <div class="warn-box" style="margin-top:10px">
            <b>빨간색</b> = 계정번호 미확정 — 회계법인(TIAS) 확인 후 입력. 임의 등록 금지.
        </div>""", unsafe_allow_html=True)

        st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.8rem">용어집</div>',
                    unsafe_allow_html=True)
        terms = [
            ("Saldeo",       "폴란드 인보이스·증빙 등록 시스템 (brainshare). 매출·비용 계정 분리 관리"),
            ("TIAS",         "외주 결산 회계법인. 시산표(Symfonia) → BS/PL 작성"),
            ("BRK (komex24)","외주 인사·급여(payroll) 대행업체"),
            ("SPS",          "외주 세무·법률 (SPS Tax & Law)"),
            ("ZUS",          "폴란드 사회보장보험 (Zakład Ubezpieczeń Społecznych). 분담금 = SKLADKI"),
            ("PIT / PIT-4",  "개인소득세 / 원천징수분 신고서식"),
            ("VAT",          "부가가치세. 표준 23%, 경감 8·5%, 영세 0%"),
            ("CIT",          "법인세"),
            ("WHT",          "원천세 (Withholding Tax)"),
            ("Symfonia",     "현지 회계 ERP. 그룹 K-IFRS 계정으로 매핑 필요"),
            ("micro-account","세무서가 부여한 회사 전용 세금납부 계좌"),
            ("CI수수료",     "브랜드가치 수수료. 월매출 × 0.3%, 반기 납부, 원천세 동반"),
            ("WITHES",       "창고 하역·운송 협력사"),
            ("e-approval",   "사내 전자 품의 시스템"),
        ]
        tr = "".join(f"""<tr>
            <td style="font-weight:600;color:#1B3A6B;white-space:nowrap">{t}</td>
            <td style="font-size:13px">{d}</td>
        </tr>""" for t, d in terms)
        st.markdown(f"""<div class="erp-wrap" style="max-height:380px">
        <table class="erp-t"><thead><tr>
            <th style="width:140px">용어</th><th>설명</th>
        </tr></thead><tbody>{tr}</tbody></table></div>""", unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────────────
    # G5 : 미결·리스크
    # ────────────────────────────────────────────────────────────────────
    with g5:
        st.markdown('<div class="sec-h" style="font-size:15px">미결 항목 · 리스크</div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="need-box">이 항목들은 확정되지 않은 사안입니다. 임의로 확정 처리하지 말고,
        회계법인 또는 경영진 확인 후 갱신하십시오.</div>
        """, unsafe_allow_html=True)

        pending = [
            ("VAT 세율 이상",
             "298/26/ZAKUP 계정의 VAT 13.3% 비표준 세율",
             "현지 회계법인 (TIAS / SPS)",
             "해당 거래 VAT 매입세액, 월 VAT 납부액, 연결 시 세금계정",
             "확인 대기", "#CC2222"),
            ("자금이체 권한 재설계",
             "작성·승인·실행이 사실상 1인 구조 — 품의 공람자(허재원·우혜선)는 공람≠승인",
             "경영진",
             "자금통제·품의 워크플로 전체",
             "의사결정 대기", "#E85C2C"),
            ("세금 신고·납부기한 확정",
             "[세무캘린더]의 기한이 잠정값. 현지 법령 기반 확정 필요",
             "현지 회계법인 / 폴란드 법령",
             "가산세 리스크",
             "확인 대기", "#E8A020"),
            ("CIT 산정방식",
             "법인세 산정방식 미기재 — 월간 선납 vs 연말 확정 방식 불명확",
             "현지 회계법인",
             "법인세 납부액·시기",
             "확인 대기", "#E8A020"),
            ("WHT 조세조약 적용",
             "CI수수료 및 그룹간거래 원천세에 한-폴 조세조약 적용 여부 미확인",
             "현지 회계법인",
             "CI수수료·그룹간거래 원천세",
             "확인 대기", "#E8A020"),
            ("AJ ECO 연결편입 범위",
             "LVP+ECO 연결 시 내부거래 식별·상계 기준 미확정",
             "본사 연결담당",
             "연결조정 분개 전체",
             "확인 대기", "#5B3EA8"),
            ("내부역할 백업담당자",
             "핵심 6개 역할(자금이체·세금·계정정보·외부파트너 등)에 백업 담당자 미지정",
             "경영진",
             "공백 발생 시 해당 역할 업무 대체 불가",
             "확인 대기", "#888"),
        ]
        for title, detail, owner, impact, status, color in pending:
            st.markdown(f"""
            <div style="background:white;border:1px solid #DDE3EE;border-left:4px solid {color};
                        border-radius:6px;padding:12px 16px;margin-bottom:8px">
                <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
                    <span style="font-size:14px;font-weight:700;color:{color}">⚠ {title}</span>
                    <span style="margin-left:auto;font-size:11px;background:#FFF8ED;
                                 padding:2px 8px;border-radius:12px;color:#7A4A00;border:1px solid #F5D5A0">
                        {status}
                    </span>
                </div>
                <div style="font-size:13px;margin-top:6px;color:#333">{detail}</div>
                <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-top:8px;font-size:12px">
                    <div><span style="color:#888">확인 주체:</span> <b>{owner}</b></div>
                    <div><span style="color:#888">영향범위:</span> {impact}</div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown('<div class="sec-h" style="font-size:14px;margin-top:.8rem">단일실패점 지도</div>',
                    unsafe_allow_html=True)
        st.markdown("""
        <div class="warn-box">현재 핵심 업무가 주재원 1인에 집중되어 있습니다.
        공백(부재) 발생 시 아래 영역이 즉시 멈춥니다.</div>
        """, unsafe_allow_html=True)

        spof = [
            ("자금이체",    "작성·승인·실행 사실상 1인",    "이체 정지 또는 무통제 전권",  "작성-승인-실행 3분리 + 백업 승인자"),
            ("세금납부",    "ZUS/PIT/VAT 산정·이체 1인",    "기한 누락 → 가산세",          "세무캘린더 D-7/D-1 알림 + 백업 담당"),
            ("계정정보",    "로그인 자격증명 단일 보관",     "접근 불가 또는 유출",         "비밀관리 도구로 분리 보관"),
            ("외부파트너",  "TIAS/BRK/SPS 연락이 1인 창구", "대응 단절",                   "연락처 역할 매핑 + 백업 담당 지정"),
        ]
        sp = "".join(f"""<tr>
            <td style="font-weight:600">{a}</td>
            <td style="font-size:13px;color:#CC2222">{c}</td>
            <td style="font-size:13px">{r}</td>
            <td style="font-size:13px;color:#1B7A4B">{m}</td>
        </tr>""" for a, c, r, m in spof)
        st.markdown(f"""<div class="erp-wrap">
        <table class="erp-t"><thead><tr>
            <th>영역</th><th>현재 구조</th><th>공백 시 위험</th><th>완화 방향</th>
        </tr></thead><tbody>{sp}</tbody></table></div>""", unsafe_allow_html=True)


# ════════════════════════════════════════════════════════════════════════
# TAB 6 : 계획 비교
# ════════════════════════════════════════════════════════════════════════
with tab6:
    st.markdown('<div class="sec-h">계획 비교</div>', unsafe_allow_html=True)
    st.markdown('<div class="sec-sub">계획(Plan) vs 실적(Actual) · LVP + ECO · 2026년 1~5월 · PLN 기준</div>',
                unsafe_allow_html=True)

    # ── 데이터 로딩 ────────────────────────────────────────────────────────
    try:
        df_pp = load("SELECT * FROM pl_plan ORDER BY entity_id, period")
    except Exception:
        df_pp = pd.DataFrame()
    try:
        df_iv = load("""
            SELECT entity_id, period,
                   SUM(COALESCE(plan_rev,0))   AS plan_rev,
                   SUM(COALESCE(actual_rev,0)) AS actual_rev,
                   COUNT(*) AS n_items
            FROM item_variance
            GROUP BY entity_id, period
            ORDER BY entity_id, period
        """)
    except Exception:
        df_iv = pd.DataFrame()
    try:
        df_iv_detail = load("""
            SELECT entity_id, period, item_type, item_category, item_name,
                   qty, plan_rev, actual_rev, achieve_rate, plan_cogs
            FROM item_variance
            WHERE plan_rev IS NOT NULL OR actual_rev IS NOT NULL
            ORDER BY entity_id, period, item_category
        """)
    except Exception:
        df_iv_detail = pd.DataFrame()
    try:
        df_sga = load("""
            SELECT entity_id, period, item, prev_amt, curr_amt, delta_amt, delta_pct, reason
            FROM sga_variance
            WHERE delta_amt IS NOT NULL AND abs(delta_amt) > 100
            ORDER BY entity_id, abs(delta_amt) DESC
        """)
    except Exception:
        df_sga = pd.DataFrame()

    # ── 서브탭 ─────────────────────────────────────────────────────────────
    v1, v2, v3, v4 = st.tabs(["매출 달성", "P&L 상세 (LVP)", "아이템 분석", "판관비 증감 (5월)"])

    # ────────────────────────────────────────────────────────────────────
    # V1 : 매출 달성 (plan vs actual from item_variance, PLN)
    # ────────────────────────────────────────────────────────────────────
    with v1:
        if df_iv.empty:
            st.info("item_variance 데이터 없음. variance_loader.py 실행 필요.")
        else:
            MONTH_LABEL = {"2026-01":"1월","2026-02":"2월","2026-03":"3월","2026-04":"4월","2026-05":"5월"}
            df_iv["월"] = df_iv["period"].map(MONTH_LABEL)
            df_iv["달성률"] = df_iv.apply(
                lambda r: r["actual_rev"]/r["plan_rev"] if r["plan_rev"] > 0 else None, axis=1)
            df_iv["달성률%"] = df_iv["달성률"].apply(lambda x: f"{x:.0%}" if x is not None else "-")

            for entity_id, label, color_plan, color_actual in [
                ("LVP", "LVP Poland (포장재 유통)", "#3A6BBB", "#1B3A6B"),
                ("ECO", "ECO Solutions Poland (물류·포장)", "#D47A2E", "#7A3E0E"),
            ]:
                sub = df_iv[df_iv["entity_id"] == entity_id].copy()
                if sub.empty:
                    continue
                st.markdown(f'<div class="sec-h" style="font-size:14px">{label}</div>',
                            unsafe_allow_html=True)
                kc1, kc2, kc3, kc4, kc5 = st.columns(5)
                cols_kcards = [kc1, kc2, kc3, kc4, kc5]
                for i, (_, row) in enumerate(sub.iterrows()):
                    ach = row["달성률"]
                    bg = "#FFF0F0" if ach is not None and ach < 0.8 else (
                         "#FFFBF0" if ach is not None and ach < 1.0 else "#F0FFF5")
                    bc = "#CC2222" if ach is not None and ach < 0.8 else (
                         "#CC7700" if ach is not None and ach < 1.0 else "#1B7A4B")
                    if i < 5:
                        cols_kcards[i].markdown(f"""
                        <div style="background:{bg};border-left:4px solid {bc};padding:10px 12px;
                                    border-radius:6px;font-size:13px">
                            <b style="color:#666">{row['월']}</b><br>
                            <span style="font-size:11px;color:#888">계획</span>
                            <b style="color:#333"> {row['plan_rev']/1e3:.0f}K</b><br>
                            <span style="font-size:11px;color:#888">실적</span>
                            <b style="color:{bc}"> {row['actual_rev']/1e3:.0f}K</b><br>
                            <b style="color:{bc};font-size:15px">{row['달성률%']}</b>
                        </div>""", unsafe_allow_html=True)

                # Chart
                fig_v = go.Figure()
                fig_v.add_bar(
                    x=sub["월"], y=sub["plan_rev"]/1e3,
                    name="계획", marker_color=color_plan, opacity=0.5,
                    text=(sub["plan_rev"]/1e3).apply(lambda x: f"{x:.0f}K"),
                    textposition="outside",
                )
                fig_v.add_bar(
                    x=sub["월"], y=sub["actual_rev"]/1e3,
                    name="실적", marker_color=color_actual,
                    text=(sub["actual_rev"]/1e3).apply(lambda x: f"{x:.0f}K"),
                    textposition="outside",
                )
                fig_v.update_layout(
                    barmode="group",
                    title=f"{label} — 월간 매출 계획 vs 실적 (천 PLN)",
                    xaxis_title="월", yaxis_title="매출 (천 PLN)",
                    legend=dict(orientation="h", y=1.12),
                    height=340, margin=dict(t=60, b=40),
                    plot_bgcolor="white",
                )
                st.plotly_chart(fig_v, use_container_width=True)

                # Achievement rate line
                fig_ach = go.Figure()
                fig_ach.add_scatter(
                    x=sub["월"], y=sub["달성률"]*100,
                    mode="lines+markers+text",
                    name="달성률", line=dict(color=color_actual, width=2),
                    marker=dict(size=8),
                    text=sub["달성률%"], textposition="top center",
                )
                fig_ach.add_hline(y=100, line_dash="dash", line_color="#888",
                                  annotation_text="100%")
                fig_ach.update_layout(
                    title=f"{label} — 월간 달성률 (%)",
                    yaxis_title="달성률 (%)", xaxis_title="월",
                    height=260, margin=dict(t=50, b=40),
                    plot_bgcolor="white",
                )
                st.plotly_chart(fig_ach, use_container_width=True)

    # ────────────────────────────────────────────────────────────────────
    # V2 : P&L 상세 (LVP, plan = pl_plan, actual = pl_monthly, both PLN)
    # ────────────────────────────────────────────────────────────────────
    with v2:
        if df_pp.empty:
            st.info("pl_plan 데이터 없음.")
        else:
            plan_lvp = df_pp[df_pp["entity_id"] == "LVP"].copy()
            try:
                act_lvp = load("SELECT * FROM pl_monthly WHERE entity_id='LVP' ORDER BY period")
            except Exception:
                act_lvp = pd.DataFrame()

            if plan_lvp.empty or act_lvp.empty:
                st.warning("LVP 계획 또는 실적 데이터 없음.")
            else:
                MONTH_LABEL = {"2026-01":"1월","2026-02":"2월","2026-03":"3월","2026-04":"4월","2026-05":"5월"}
                plan_lvp["월"] = plan_lvp["period"].map(MONTH_LABEL)
                act_lvp["월"]  = act_lvp["period"].map(MONTH_LABEL)
                merged = plan_lvp.merge(act_lvp, on="period", suffixes=("_p","_a"))
                # NULL → NaN 강제 변환 (object dtype 방지)
                for _c in merged.columns:
                    if _c not in ("period", "entity_id_p", "entity_id_a", "currency_p",
                                  "currency_a", "source_file_p", "source_file_a", "월_p", "월_a"):
                        merged[_c] = pd.to_numeric(merged[_c], errors="coerce")

                for metric, col_p, col_a, title in [
                    ("매출",    "revenue_p",    "revenue_a",    "영업수익"),
                    ("매총이익","gross_profit_p","gross_profit_a","매출총이익"),
                    ("판관비",  "sga_p",        "sga_a",        "판매비와관리비"),
                    ("영업이익","op_income_p",  "op_income_a",  "영업이익"),
                ]:
                    if col_p not in merged.columns or col_a not in merged.columns:
                        continue
                    fig_m = go.Figure()
                    fig_m.add_bar(
                        x=merged["월_p"], y=merged[col_p]/1e3,
                        name="계획", marker_color="#3A6BBB", opacity=0.5,
                    )
                    fig_m.add_bar(
                        x=merged["월_p"], y=merged[col_a]/1e3,
                        name="실적", marker_color="#1B3A6B",
                    )
                    if "이익" in title:
                        fig_m.add_hline(y=0, line_dash="dash", line_color="#CC2222", line_width=1)
                    fig_m.update_layout(
                        barmode="group",
                        title=f"LVP — {title} 계획 vs 실적 (천 PLN)",
                        height=280, margin=dict(t=50,b=30),
                        plot_bgcolor="white",
                        legend=dict(orientation="h", y=1.12),
                    )
                    st.plotly_chart(fig_m, use_container_width=True)

                # Variance table
                st.markdown('<div class="sec-h" style="font-size:13px">LVP 월별 P&L 비교 (단위: 천 PLN)</div>',
                            unsafe_allow_html=True)
                trows = []
                for _, r in merged.iterrows():
                    rev_ach = r["revenue_a"]/r["revenue_p"] if r["revenue_p"] else None
                    op_ach  = None
                    try:
                        op_ach = r["op_income_a"]/r["op_income_p"] if r["op_income_p"] and r["op_income_p"] > 0 else None
                    except Exception:
                        pass
                    def _k(v):
                        return f"{v/1e3:.0f}" if v is not None else "-"
                    op_a = r['op_income_a']
                    op_color = '#CC2222' if (op_a is not None and op_a < 0) else '#1B7A4B'
                    trows.append(f"""<tr>
                        <td class="c">{r['월_p']}</td>
                        <td class="r">{_k(r['revenue_p'])}</td>
                        <td class="r">{_k(r['revenue_a'])}</td>
                        <td class="r" style="color:{'#CC2222' if rev_ach and rev_ach<0.8 else '#1B7A4B'}">{f'{rev_ach:.0%}' if rev_ach else '-'}</td>
                        <td class="r">{_k(r['gross_profit_p'])}</td>
                        <td class="r">{_k(r['gross_profit_a'])}</td>
                        <td class="r">{_k(r['sga_p'])}</td>
                        <td class="r">{_k(r['sga_a'])}</td>
                        <td class="r" style="color:{op_color}">{_k(r['op_income_p'])}</td>
                        <td class="r" style="color:{op_color}">{_k(r['op_income_a'])}</td>
                    </tr>""")
                st.markdown(f"""<div class="erp-wrap">
                <table class="erp-t"><thead><tr>
                    <th>월</th>
                    <th class="r">매출(계)</th><th class="r">매출(실)</th><th class="r">달성</th>
                    <th class="r">매총(계)</th><th class="r">매총(실)</th>
                    <th class="r">판관(계)</th><th class="r">판관(실)</th>
                    <th class="r">영이(계)</th><th class="r">영이(실)</th>
                </tr></thead><tbody>{''.join(trows)}</tbody></table></div>""",
                unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────────────
    # V3 : 아이템 분석
    # ────────────────────────────────────────────────────────────────────
    with v3:
        if df_iv_detail.empty:
            st.info("item_variance 데이터 없음.")
        else:
            MONTH_LABEL = {"2026-01":"1월","2026-02":"2월","2026-03":"3월","2026-04":"4월","2026-05":"5월"}
            entity_sel = st.radio("법인 선택", ["LVP (폴란드)", "ECO (에코)"],
                                  horizontal=True, key="v3_entity")
            eid = "LVP" if "LVP" in entity_sel else "ECO"

            sub = df_iv_detail[df_iv_detail["entity_id"] == eid].copy()
            sub["월"] = sub["period"].map(MONTH_LABEL)
            sub = sub[sub["plan_rev"].notna() | sub["actual_rev"].notna()]
            sub["plan_rev"]   = sub["plan_rev"].fillna(0)
            sub["actual_rev"] = sub["actual_rev"].fillna(0)
            sub["차이"] = sub["actual_rev"] - sub["plan_rev"]
            sub["달성률%"] = sub.apply(
                lambda r: f"{r['actual_rev']/r['plan_rev']:.0%}" if r["plan_rev"] > 0 else "신규",
                axis=1
            )

            # Category summary heatmap-style table
            st.markdown('<div class="sec-sub">중분류별 월간 달성 현황 (천 PLN)</div>', unsafe_allow_html=True)
            cat_summary = sub.groupby(["item_category","월"]).agg(
                plan=("plan_rev","sum"), actual=("actual_rev","sum")
            ).reset_index()
            cat_summary["ach"] = cat_summary.apply(
                lambda r: r["actual"]/r["plan"] if r["plan"] > 0 else None, axis=1
            )
            months_order = ["1월","2월","3월","4월","5월"]
            cats = sorted(cat_summary["item_category"].dropna().unique())
            header_cells = "<th>항목</th>" + "".join(f"<th>{m}</th>" for m in months_order)
            cat_rows = []
            for cat in cats:
                row_cells = f"<td style='font-weight:600;font-size:12px'>{cat}</td>"
                for m in months_order:
                    cell = cat_summary[(cat_summary["item_category"]==cat) & (cat_summary["월"]==m)]
                    if cell.empty:
                        row_cells += "<td class='c' style='color:#ccc'>-</td>"
                    else:
                        ach = cell.iloc[0]["ach"]
                        act = cell.iloc[0]["actual"]
                        pln = cell.iloc[0]["plan"]
                        if ach is None:
                            bg = "#F7F9FD"; color = "#555"
                            txt = f"{act/1e3:.0f}K"
                        elif ach >= 1.0:
                            bg = "#E8F5EE"; color = "#1B7A4B"
                            txt = f"{act/1e3:.0f}K<br><small>{ach:.0%}</small>"
                        elif ach >= 0.7:
                            bg = "#FFF8ED"; color = "#CC7700"
                            txt = f"{act/1e3:.0f}K<br><small>{ach:.0%}</small>"
                        else:
                            bg = "#FFF0F0"; color = "#CC2222"
                            txt = f"{act/1e3:.0f}K<br><small>{ach:.0%}</small>"
                        row_cells += f"<td class='c' style='background:{bg};color:{color};font-size:12px'>{txt}</td>"
                cat_rows.append(f"<tr>{row_cells}</tr>")
            st.markdown(f"""<div class="erp-wrap" style="max-height:420px">
            <table class="erp-t"><thead><tr>{header_cells}</tr></thead>
            <tbody>{''.join(cat_rows)}</tbody></table></div>""", unsafe_allow_html=True)
            st.markdown("""<div class="info-box" style="font-size:12px;margin-top:6px">
            <b>초록</b> ≥100% | <b>주황</b> 70~99% | <b>빨강</b> &lt;70% | 단위: 천 PLN</div>""",
                        unsafe_allow_html=True)

            # Detail table
            st.markdown('<div class="sec-h" style="font-size:13px;margin-top:.8rem">전체 상세 (계획·실적 있는 항목만)</div>',
                        unsafe_allow_html=True)
            disp = sub[sub["plan_rev"] > 0].sort_values(["월","차이"]).reset_index(drop=True)
            if not disp.empty:
                drows = ""
                for _, row in disp.iterrows():
                    color = "#CC2222" if row["차이"] < -50000 else (
                            "#CC7700" if row["차이"] < 0 else "#1B7A4B")
                    drows += f"""<tr>
                        <td class="c">{row['월']}</td>
                        <td style="font-size:12px">{row['item_category'] or ''}</td>
                        <td style="font-size:11px;color:#666">{(row['item_name'] or '')[:35]}</td>
                        <td class="r">{row['plan_rev']/1e3:.1f}</td>
                        <td class="r" style="color:{color}">{row['actual_rev']/1e3:.1f}</td>
                        <td class="r" style="color:{color}">{row['차이']/1e3:.1f}</td>
                        <td class="c" style="color:{color}">{row['달성률%']}</td>
                    </tr>"""
                st.markdown(f"""<div class="erp-wrap" style="max-height:380px">
                <table class="erp-t"><thead><tr>
                    <th>월</th><th>중분류</th><th>소분류</th>
                    <th class="r">계획(K)</th><th class="r">실적(K)</th>
                    <th class="r">차이(K)</th><th>달성</th>
                </tr></thead><tbody>{drows}</tbody></table></div>""",
                unsafe_allow_html=True)

    # ────────────────────────────────────────────────────────────────────
    # V4 : 판관비 증감 (5월 기준)
    # ────────────────────────────────────────────────────────────────────
    with v4:
        if df_sga.empty:
            st.info("sga_variance 데이터 없음.")
        else:
            st.markdown('<div class="info-box">5월 당월 vs 4월 전월 증감 (현지통화 · PLN). 수식 오류 항목 제외.</div>',
                        unsafe_allow_html=True)
            sga_c1, sga_c2 = st.columns(2)
            for col, entity_id, label in [
                (sga_c1, "LVP", "LVP Poland"),
                (sga_c2, "ECO", "ECO Solutions"),
            ]:
                with col:
                    st.markdown(f'<div class="sec-h" style="font-size:14px">{label}</div>',
                                unsafe_allow_html=True)
                    sub = df_sga[df_sga["entity_id"]==entity_id].copy()
                    if sub.empty:
                        st.markdown("데이터 없음")
                        continue
                    srows = ""
                    for _, r in sub.iterrows():
                        delta = r["delta_amt"]
                        pct   = r["delta_pct"]
                        color = "#CC2222" if delta and delta > 0 else "#1B7A4B"
                        pct_str = f"{pct:.1%}" if pct is not None else "-"
                        srows += f"""<tr>
                            <td style="font-size:12px">{r['item']}</td>
                            <td class="r" style="font-size:12px">{f"{r['prev_amt']:,.0f}" if r['prev_amt'] else '-'}</td>
                            <td class="r" style="font-size:12px">{f"{r['curr_amt']:,.0f}" if r['curr_amt'] else '-'}</td>
                            <td class="r" style="color:{color};font-size:12px">{f"{delta:+,.0f}" if delta else '-'}</td>
                            <td class="c" style="color:{color};font-size:12px">{pct_str}</td>
                            <td style="font-size:11px;color:#555">{(str(r['reason']) if r['reason'] and r['reason'] == r['reason'] else '')[:40]}</td>
                        </tr>"""
                    st.markdown(f"""<div class="erp-wrap" style="max-height:560px">
                    <table class="erp-t"><thead><tr>
                        <th>항목</th><th class="r">전월</th><th class="r">당월</th>
                        <th class="r">증감</th><th>%</th><th>사유</th>
                    </tr></thead><tbody>{srows}</tbody></table></div>""",
                    unsafe_allow_html=True)
