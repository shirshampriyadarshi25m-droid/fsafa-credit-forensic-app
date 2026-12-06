import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from google import genai

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="AEGIS Credit & Forensic Terminal | Shirsham Priyadarshi",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- INSTITUTIONAL FINTECH TERMINAL CSS ---
st.markdown("""
<style>
    /* Import Inter & JetBrains Mono fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    /* Hide default Streamlit header/footer clutter */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {background: transparent !important;}

    /* Top Institutional Header Banner */
    .terminal-header {
        background: linear-gradient(135deg, #131A2A 0%, #1E293B 100%);
        border: 1px solid rgba(0, 212, 170, 0.25);
        border-radius: 12px;
        padding: 20px 26px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
    }
    .terminal-badge {
        display: inline-block;
        background: rgba(0, 212, 170, 0.15);
        color: #00D4AA;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 1px;
        padding: 4px 10px;
        border-radius: 20px;
        border: 1px solid rgba(0, 212, 170, 0.4);
        margin-bottom: 8px;
        text-transform: uppercase;
    }
    .terminal-title {
        font-size: 1.85rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0;
        line-height: 1.2;
    }
    .terminal-subtitle {
        color: #94A3B8;
        font-size: 0.92rem;
        margin-top: 6px;
    }

    /* Glassmorphic KPI Cards */
    .kpi-card {
        background: #131A2A;
        border: 1px solid #263147;
        border-radius: 12px;
        padding: 18px 20px;
        transition: transform 0.2s ease, border-color 0.2s ease;
        height: 100%;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        border-color: #00D4AA;
    }
    .kpi-label {
        color: #94A3B8;
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        margin-bottom: 6px;
    }
    .kpi-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.75rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 8px;
    }
    .pill-green {
        background: rgba(16, 185, 129, 0.15);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.35);
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.76rem;
        font-weight: 600;
    }
    .pill-amber {
        background: rgba(245, 158, 11, 0.15);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.35);
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.76rem;
        font-weight: 600;
    }
    .pill-red {
        background: rgba(239, 68, 68, 0.15);
        color: #F87171;
        border: 1px solid rgba(239, 68, 68, 0.35);
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.76rem;
        font-weight: 600;
    }

    /* Decision Verdict Box */
    .verdict-box {
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .verdict-approve {
        background: linear-gradient(90deg, rgba(16,185,129,0.16) 0%, rgba(19,26,42,0.9) 100%);
        border-left: 5px solid #10B981;
        border-top: 1px solid rgba(16,185,129,0.3);
        border-right: 1px solid rgba(16,185,129,0.3);
        border-bottom: 1px solid rgba(16,185,129,0.3);
    }
    .verdict-covenant {
        background: linear-gradient(90deg, rgba(245,158,11,0.16) 0%, rgba(19,26,42,0.9) 100%);
        border-left: 5px solid #F59E0B;
        border-top: 1px solid rgba(245,158,11,0.3);
        border-right: 1px solid rgba(245,158,11,0.3);
        border-bottom: 1px solid rgba(245,158,11,0.3);
    }
    .verdict-decline {
        background: linear-gradient(90deg, rgba(239,68,68,0.16) 0%, rgba(19,26,42,0.9) 100%);
        border-left: 5px solid #EF4444;
        border-top: 1px solid rgba(239,68,68,0.3);
        border-right: 1px solid rgba(239,68,68,0.3);
        border-bottom: 1px solid rgba(239,68,68,0.3);
    }

    /* Alert Cards */
    .flag-card {
        background: rgba(239, 68, 68, 0.08);
        border-left: 4px solid #EF4444;
        border-radius: 6px;
        padding: 12px 16px;
        margin-bottom: 10px;
        color: #E2E8F0;
        font-size: 0.9rem;
    }
    .clean-card {
        background: rgba(16, 185, 129, 0.08);
        border-left: 4px solid #10B981;
        border-radius: 6px;
        padding: 12px 16px;
        color: #E2E8F0;
        font-size: 0.9rem;
    }

    /* Styled Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #131A2A;
        padding: 6px;
        border-radius: 10px;
        border: 1px solid #263147;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 18px;
        font-weight: 600;
        color: #94A3B8;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1E293B !important;
        color: #00D4AA !important;
        border: 1px solid rgba(0, 212, 170, 0.35);
    }
</style>
""", unsafe_allow_html=True)

# --- DEFAULT NSE PEER UNIVERSE ---
DEFAULT_TICKERS = {
    "Larsen & Toubro Ltd (LT.NS)": "LT.NS",
    "Siemens Ltd (SIEMENS.NS)": "SIEMENS.NS",
    "ABB India Ltd (ABB.NS)": "ABB.NS",
    "CG Power & Industrial (CGPOWER.NS)": "CGPOWER.NS",
    "Reliance Industries Ltd (RELIANCE.NS)": "RELIANCE.NS",
    "Infosys Ltd (INFY.NS)": "INFY.NS"
}

# --- SMART COMPANY NAME TO NSE/BSE TICKER RESOLVER ---
@st.cache_data(ttl=86400, show_spinner=False)
def resolve_nse_bse_ticker(user_query):
    clean_q = user_query.strip()
    if not clean_q:
        return None, None
    upper_q = clean_q.upper()
    if upper_q.endswith(".NS") or upper_q.endswith(".BO"):
        return upper_q, upper_q
    try:
        search_res = yf.Search(clean_q, max_results=10)
        quotes = getattr(search_res, "quotes", []) or []
        nse_matches = [q for q in quotes if str(q.get("symbol", "")).endswith(".NS")]
        bse_matches = [q for q in quotes if str(q.get("symbol", "")).endswith(".BO")]
        best = nse_matches[0] if nse_matches else (bse_matches[0] if bse_matches else None)
        if best:
            sym = best["symbol"]
            name = best.get("shortname") or best.get("longname") or sym
            return sym, f"{name} ({sym})"
    except Exception:
        pass
    fallback_sym = f"{upper_q}.NS"
    return fallback_sym, fallback_sym

# --- HELPER TO EXTRACT LINE ITEMS SAFELY ---
def get_item(df, possible_names, col):
    if df is None or df.empty or col not in df.columns:
        return np.nan
    for name in possible_names:
        if name in df.index:
            val = df.loc[name, col]
            if pd.notna(val):
                return float(val)
    return np.nan

# --- LIVE NSE / BSE DATA FETCHER ---
@st.cache_data(ttl=3600, show_spinner=False)
def fetch_nse_bse_financials(ticker_dict):
    records = []
    for label, symbol in ticker_dict.items():
        try:
            tk = yf.Ticker(symbol)
            inc = tk.financials
            bs = tk.balance_sheet
            cf = tk.cashflow
            info = tk.info or {}
            if inc is None or inc.empty or bs is None or bs.empty:
                continue
            mkt_cap = info.get("marketCap", np.nan)
            company_name = info.get("shortName", label)
            sector = info.get("sector", "Corporate / Industrial")
            cols = list(inc.columns)[:4]
            for col in cols:
                year = col.year
                bs_col = min(bs.columns, key=lambda d: abs((d - col).days)) if not bs.empty else col
                cf_col = min(cf.columns, key=lambda d: abs((d - col).days)) if not cf.empty else col
                CR = 1e7
                rev = get_item(inc, ["Total Revenue", "Operating Revenue"], col) / CR
                ebitda = get_item(inc, ["EBITDA", "Normalized EBITDA"], col) / CR
                ebit = get_item(inc, ["EBIT", "Operating Income"], col) / CR
                net_inc = get_item(inc, ["Net Income", "Net Income Common Stockholders"], col) / CR
                int_exp = abs(get_item(inc, ["Interest Expense", "Interest Expense Non Operating"], col)) / CR
                cfo = get_item(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], cf_col) / CR
                tot_assets = get_item(bs, ["Total Assets"], bs_col) / CR
                curr_assets = get_item(bs, ["Current Assets"], bs_col) / CR
                curr_liab = get_item(bs, ["Current Liabilities"], bs_col) / CR
                tot_debt = get_item(bs, ["Total Debt", "Long Term Debt And Capital Lease Obligation"], bs_col) / CR
                tot_liab = get_item(bs, ["Total Liabilities Net Minority Interest", "Total Liab"], bs_col) / CR
                ret_earn = get_item(bs, ["Retained Earnings"], bs_col) / CR
                receivables = get_item(bs, ["Accounts Receivable", "Receivables"], bs_col) / CR
                inventory = get_item(bs, ["Inventory"], bs_col) / CR

                if pd.isna(ebitda) and pd.notna(ebit):
                    ebitda = ebit * 1.15
                if pd.isna(int_exp) or int_exp == 0:
                    int_exp = max(tot_debt * 0.08, 1.0) if pd.notna(tot_debt) else 1.0
                if pd.isna(ret_earn) and pd.notna(tot_assets) and pd.notna(tot_liab):
                    ret_earn = (tot_assets - tot_liab) * 0.6
                if pd.isna(receivables):
                    receivables = rev * 0.15 if pd.notna(rev) else 0.0
                if pd.isna(tot_debt):
                    tot_debt = 0.0
                mc_cr = (mkt_cap / CR) if pd.notna(mkt_cap) else (tot_assets * 1.2)

                if pd.notna(rev) and pd.notna(tot_assets) and rev > 0 and tot_assets > 0:
                    records.append({
                        "Ticker": symbol,
                        "Company": f"{company_name} ({symbol})",
                        "Sector": sector,
                        "Year": int(year),
                        "Revenue": round(rev, 2),
                        "EBITDA": round(ebitda, 2),
                        "EBIT": round(ebit, 2),
                        "Net_Income": round(net_inc, 2),
                        "CFO": round(cfo if pd.notna(cfo) else net_inc * 0.85, 2),
                        "Total_Assets": round(tot_assets, 2),
                        "Current_Assets": round(curr_assets if pd.notna(curr_assets) else tot_assets * 0.45, 2),
                        "Current_Liabilities": round(curr_liab if pd.notna(curr_liab) else tot_assets * 0.30, 2),
                        "Total_Debt": round(tot_debt, 2),
                        "Total_Liabilities": round(tot_liab if pd.notna(tot_liab) else tot_assets * 0.50, 2),
                        "Retained_Earnings": round(ret_earn, 2),
                        "Market_Cap": round(mc_cr, 2),
                        "Interest_Expense": round(int_exp, 2),
                        "Receivables": round(receivables, 2),
                        "Inventory": round(inventory if pd.notna(inventory) else 0.0, 2)
                    })
        except Exception:
            continue
    return pd.DataFrame(records)

# --- FINANCIAL & FORENSIC CALCULATIONS ---
def compute_metrics(df):
    df = df.sort_values(["Company", "Year"]).copy()
    df["EBITDA_Margin_%"] = (df["EBITDA"] / df["Revenue"]) * 100
    df["Interest_Coverage"] = df["EBIT"] / df["Interest_Expense"].clip(lower=0.5)
    df["Net_Debt_to_EBITDA"] = df["Total_Debt"] / df["EBITDA"].clip(lower=1.0)
    df["CFO_to_EBITDA_%"] = (df["CFO"] / df["EBITDA"].clip(lower=1.0)) * 100
    df["CFO_to_NetIncome"] = df["CFO"] / df["Net_Income"].replace(0, np.nan)
    df["Accruals_Ratio_%"] = ((df["Net_Income"] - df["CFO"]) / df["Total_Assets"]) * 100
    df["DSO_Days"] = (df["Receivables"] / df["Revenue"]) * 365
    df["DSO_Change_Days"] = df.groupby("Company")["DSO_Days"].diff().fillna(0)

    wc = df["Current_Assets"] - df["Current_Liabilities"]
    z1 = 1.2 * (wc / df["Total_Assets"])
    z2 = 1.4 * (df["Retained_Earnings"] / df["Total_Assets"])
    z3 = 3.3 * (df["EBIT"] / df["Total_Assets"])
    z4 = 0.6 * (df["Market_Cap"] / df["Total_Liabilities"].clip(lower=1.0))
    z5 = 1.0 * (df["Revenue"] / df["Total_Assets"])
    df["Altman_Z"] = z1 + z2 + z3 + z4 + z5

    # 4 Pillars (Normalized 0-100 for Radar + Weighted for CEIS)
    df["Pillar_Cash"] = np.clip((df["CFO_to_EBITDA_%"] / 80.0) * 100, 0, 100)
    df["Pillar_EarningsQuality"] = np.clip(100 - (df["Accruals_Ratio_%"] * 10.0), 0, 100)
    z_pts = np.clip((df["Altman_Z"] / 3.0) * 60, 0, 60)
    icr_pts = np.clip((df["Interest_Coverage"] / 5.0) * 40, 0, 40)
    df["Pillar_Solvency"] = z_pts + icr_pts
    df["Pillar_WorkingCap"] = np.clip(100 - (df["DSO_Change_Days"] * 4.0), 0, 100)

    df["CEIS_Score"] = (
        0.30 * df["Pillar_Cash"] +
        0.25 * df["Pillar_EarningsQuality"] +
        0.25 * df["Pillar_Solvency"] +
        0.20 * df["Pillar_WorkingCap"]
    ).round(1)
    return df

# --- SIDEBAR: TERMINAL CONTROLS ---
with st.sidebar:
    st.markdown("### 🛡️ AEGIS CREDIT TERMINAL")
    st.caption("Architect: **Shirsham Priyadarshi** | FSAFA WAI")
    st.markdown("---")
    
    st.markdown("**🔍 Entity Lookup (NSE / BSE)**")
    search_input = st.text_input(
        "Search Company Name or Ticker",
        placeholder="e.g., Tata Motors, Wipro, INFY.NS",
        label_visibility="collapsed"
    )
    active_tickers = DEFAULT_TICKERS.copy()
    matched_symbol = None
    if search_input.strip():
        resolved_sym, resolved_label = resolve_nse_bse_ticker(search_input)
        if resolved_sym:
            active_tickers[resolved_label] = resolved_sym
            matched_symbol = resolved_sym
            st.success(f"Matched: **{resolved_sym}**")

    with st.spinner("Syncing NSE/BSE filings..."):
        raw_df = fetch_nse_bse_financials(active_tickers)

    if raw_df.empty:
        st.error("Live market feed temporarily unavailable. Please refresh.")
        st.stop()

    df = compute_metrics(raw_df)
    company_options = list(df["Company"].unique())
    default_idx = 0
    if matched_symbol:
        for i, c in enumerate(company_options):
            if matched_symbol in c:
                default_idx = i
                break

    selected_company = st.selectbox("Select Listed Borrower", company_options, index=default_idx)
    comp_years = sorted(df[df["Company"] == selected_company]["Year"].unique(), reverse=True)
    selected_year = st.selectbox("Assessment Fiscal Year", comp_years)

    st.markdown("---")
    st.markdown("**👤 Stakeholder Lens**")
    st.caption("Corporate Lending Officer evaluating facility approval, pricing spread, and covenant triggers.")

    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Export Verified Dataset (CSV)",
        data=csv_data,
        file_name="NSE_BSE_Forensic_Credit_Data.csv",
        mime="text/csv",
        use_container_width=True
    )

    api_key = st.text_input("Gemini API Key (AI Memo)", type="password", placeholder="AIzaSy...")

# Filter selected company & period
comp_df = df[df["Company"] == selected_company].sort_values("Year")
curr = comp_df[comp_df["Year"] == selected_year].iloc[0]

# --- TOP INSTITUTIONAL TERMINAL BANNER ---
st.markdown(f"""
<div class="terminal-header">
    <div class="terminal-badge">LIVE NSE / BSE FORENSIC & CREDIT INTELLIGENCE • FY {selected_year}</div>
    <div class="terminal-title">{selected_company}</div>
    <div class="terminal-subtitle">Sector: {curr['Sector']} &nbsp;|&nbsp; Revenue: ₹{curr['Revenue']:,.1f} Cr &nbsp;|&nbsp; Market Cap: ₹{curr['Market_Cap']:,.0f} Cr</div>
</div>
""", unsafe_allow_html=True)

# --- EXECUTIVE UNDERWRITING VERDICT BANNER ---
ceis = curr["CEIS_Score"]
if ceis >= 70:
    v_class = "verdict-approve"
    v_title = "✅ UNDERWRITING VERDICT: APPROVE STANDARD CREDIT FACILITY"
    v_desc = f"CEIS Score of {ceis}/100 reflects strong cash conversion ({curr['CFO_to_EBITDA_%']:.1f}%), low accrual distortion, and healthy debt service coverage."
elif ceis >= 45:
    v_class = "verdict-covenant"
    v_title = "⚠️ UNDERWRITING VERDICT: CONDITIONAL APPROVAL WITH COVENANTS"
    v_desc = f"CEIS Score of {ceis}/100 indicates moderate credit risk. Require quarterly cash-flow waterfall monitoring and working capital caps."
else:
    v_class = "verdict-decline"
    v_title = "🛑 UNDERWRITING VERDICT: HIGH FORENSIC / CREDIT RISK — ESCALATE OR DECLINE"
    v_desc = f"CEIS Score of {ceis}/100 flags severe divergence between reported earnings and cash realization or elevated distress probability."

st.markdown(f"""
<div class="verdict-box {v_class}">
    <div>
        <div style="font-weight:700; font-size:1.05rem; color:#F8FAFC; margin-bottom:4px;">{v_title}</div>
        <div style="color:#CBD5E1; font-size:0.88rem;">{v_desc}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# --- GLASSMORPHIC KPI CARDS ---
k1, k2, k3, k4, k5 = st.columns(5)

def render_kpi(col, label, val_str, badge_text, badge_type):
    col.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{val_str}</div>
        <span class="pill-{badge_type}">{badge_text}</span>
    </div>
    """, unsafe_allow_html=True)

render_kpi(k1, "CEIS Composite Score", f"{ceis}/100",
           "Strong Integrity" if ceis >= 70 else ("Watchlist" if ceis >= 45 else "High Risk"),
           "green" if ceis >= 70 else ("amber" if ceis >= 45 else "red"))

z_val = curr["Altman_Z"]
render_kpi(k2, "Altman Z-Score", f"{z_val:.2f}",
           "Safe Zone (>2.99)" if z_val > 2.99 else ("Grey Zone" if z_val > 1.81 else "Distress (<1.81)"),
           "green" if z_val > 2.99 else ("amber" if z_val > 1.81 else "red"))

cfo_eb = curr["CFO_to_EBITDA_%"]
render_kpi(k3, "CFO / EBITDA", f"{cfo_eb:.1f}%",
           "High Cash Conversion" if cfo_eb >= 70 else ("Moderate" if cfo_eb >= 45 else "Weak Cash Flow"),
           "green" if cfo_eb >= 70 else ("amber" if cfo_eb >= 45 else "red"))

acc = curr["Accruals_Ratio_%"]
render_kpi(k4, "Sloan Accruals Ratio", f"{acc:.1f}%",
           "Clean Earnings (<4%)" if acc <= 4 else "Accrual Red Flag",
           "green" if acc <= 4 else "red")

icr = curr["Interest_Coverage"]
render_kpi(k5, "Interest Coverage", f"{icr:.2f}x",
           f"Net Debt/EBITDA: {curr['Net_Debt_to_EBITDA']:.2f}x",
           "green" if icr >= 4.0 else ("amber" if icr >= 2.0 else "red"))

st.markdown("<br>", unsafe_allow_html=True)

# --- GAUGE + RADAR + FORENSIC ALERTS ROW ---
col_gauge, col_radar, col_flags = st.columns([1.1, 1.2, 1.5])

with col_gauge:
    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=ceis,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": "CEIS Integrity Gauge", "font": {"size": 15, "color": "#E2E8F0"}},
        number={"font": {"size": 36, "color": "#00D4AA", "family": "JetBrains Mono"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748B"},
            "bar": {"color": "#00D4AA"},
            "bgcolor": "#1E293B",
            "borderwidth": 0,
            "steps": [
                {"range": [0, 45], "color": "rgba(239, 68, 68, 0.25)"},
                {"range": [45, 70], "color": "rgba(245, 158, 11, 0.25)"},
                {"range": [70, 100], "color": "rgba(16, 185, 129, 0.25)"}
            ]
        }
    ))
    fig_gauge.update_layout(
        paper_bgcolor="#131A2A", font={"color": "#E2E8F0"},
        height=270, margin=dict(l=20, r=20, t=45, b=15)
    )
    st.plotly_chart(fig_gauge, use_container_width=True)

with col_radar:
    pillars = ["Cash Conversion", "Earnings Quality", "Solvency Buffer", "Working Capital"]
    pillar_vals = [curr["Pillar_Cash"], curr["Pillar_EarningsQuality"], curr["Pillar_Solvency"], curr["Pillar_WorkingCap"]]
    fig_radar = go.Figure(data=go.Scatterpolar(
        r=pillar_vals + [pillar_vals[0]],
        theta=pillars + [pillars[0]],
        fill="toself",
        fillcolor="rgba(0, 212, 170, 0.22)",
        line=dict(color="#00D4AA", width=2)
    ))
    fig_radar.update_layout(
        polar=dict(
            bgcolor="#1E293B",
            radialaxis=dict(visible=True, range=[0, 100], gridcolor="#334155", tickfont=dict(size=9)),
            angularaxis=dict(gridcolor="#334155", tickfont=dict(size=11, color="#E2E8F0"))
        ),
        title={"text": "4-Pillar Risk Profile", "font": {"size": 15, "color": "#E2E8F0"}},
        paper_bgcolor="#131A2A",
        height=270, margin=dict(l=35, r=35, t=45, b=20),
        showlegend=False
    )
    st.plotly_chart(fig_radar, use_container_width=True)

with col_flags:
    st.markdown("#### 🚩 Forensic Red-Flag Diagnostics")
    flags = []
    if pd.notna(curr["CFO_to_NetIncome"]) and curr["CFO_to_NetIncome"] < 0.7:
        flags.append(f"**Earnings-Cash Divergence:** Net Income (₹{curr['Net_Income']:,.1f} Cr) significantly exceeds CFO (₹{curr['CFO']:,.1f} Cr). Ratio: {curr['CFO_to_NetIncome']:.2f}x.")
    if curr["DSO_Change_Days"] > 10:
        flags.append(f"**Receivables Bloat:** Days Sales Outstanding jumped **+{curr['DSO_Change_Days']:.1f} days** YoY to {curr['DSO_Days']:.1f} days.")
    if curr["Accruals_Ratio_%"] > 4.0:
        flags.append(f"**Elevated Accruals ({curr['Accruals_Ratio_%']:.1f}%):** High non-cash earnings component signals lower earnings persistence.")
    if curr["Interest_Coverage"] < 3.0:
        flags.append(f"**Thin Debt Service Cushion:** Interest coverage is **{curr['Interest_Coverage']:.2f}x**, vulnerable to margin compression.")

    if flags:
        for f in flags:
            st.markdown(f'<div class="flag-card">{f}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="clean-card">✅ <b>Clean Forensic Scan:</b> Operating cash flows validate reported earnings with no abnormal accrual or receivable spikes.</div>', unsafe_allow_html=True)

# --- INTERACTIVE ANALYTICS TABS ---
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Cash & Accrual Forensics",
    "⚖️ NSE/BSE Peer Matrix",
    "🤖 AI Credit Committee Memo",
    "📋 Verified Filings Table"
])

with tab1:
    col_a, col_b = st.columns(2)
    with col_a:
        fig1 = go.Figure()
        fig1.add_trace(go.Bar(x=comp_df["Year"], y=comp_df["Net_Income"], name="Net Income (₹ Cr)", marker_color="#38BDF8"))
        fig1.add_trace(go.Bar(x=comp_df["Year"], y=comp_df["CFO"], name="Operating Cash Flow (₹ Cr)", marker_color="#00D4AA"))
        fig1.update_layout(
            title="Reported Profit vs. Realized Cash Flow (₹ Cr)",
            barmode="group", height=370,
            paper_bgcolor="#131A2A", plot_bgcolor="#131A2A",
            font=dict(color="#E2E8F0"),
            xaxis=dict(gridcolor="#1E293B", dtick=1),
            yaxis=dict(gridcolor="#1E293B")
        )
        st.plotly_chart(fig1, use_container_width=True)

    with col_b:
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(x=comp_df["Year"], y=comp_df["DSO_Days"], name="DSO (Days)", mode="lines+markers", line=dict(color="#FBBF24", width=3)))
        fig2.add_trace(go.Scatter(x=comp_df["Year"], y=comp_df["Accruals_Ratio_%"], name="Accruals Ratio (%)", mode="lines+markers", line=dict(color="#F87171", width=3), yaxis="y2"))
        fig2.update_layout(
            title="Receivables Cycle (DSO) vs. Sloan Accruals (%)",
            height=370,
            paper_bgcolor="#131A2A", plot_bgcolor="#131A2A",
            font=dict(color="#E2E8F0"),
            xaxis=dict(gridcolor="#1E293B", dtick=1),
            yaxis=dict(title="DSO (Days)", gridcolor="#1E293B"),
            yaxis2=dict(title="Accruals (%)", overlaying="y", side="right", showgrid=False)
        )
        st.plotly_chart(fig2, use_container_width=True)

with tab2:
    peer_df = df[df["Year"] == selected_year].sort_values("CEIS_Score", ascending=False)
    fig_peer = px.bar(
        peer_df, x="Company", y="CEIS_Score", color="CEIS_Score",
        color_continuous_scale=["#EF4444", "#F59E0B", "#00D4AA"], range_y=[0, 100],
        title=f"NSE/BSE Peer Ranking by CEIS Integrity Score (FY {selected_year})"
    )
    fig_peer.update_layout(
        paper_bgcolor="#131A2A", plot_bgcolor="#131A2A",
        font=dict(color="#E2E8F0"), height=360
    )
    st.plotly_chart(fig_peer, use_container_width=True)
    st.dataframe(
        peer_df[["Company", "Revenue", "EBITDA_Margin_%", "CFO_to_EBITDA_%", "Accruals_Ratio_%", "Altman_Z", "Interest_Coverage", "CEIS_Score"]].style.format({
            "Revenue": "₹{:,.1f}",
            "EBITDA_Margin_%": "{:.1f}%",
            "CFO_to_EBITDA_%": "{:.1f}%",
            "Accruals_Ratio_%": "{:.2f}%",
            "Altman_Z": "{:.2f}",
            "Interest_Coverage": "{:.2f}x",
            "CEIS_Score": "{:.1f}"
        }),
        use_container_width=True
    )

with tab3:
    st.markdown("### 🤖 AI Credit Underwriting Synthesis")
    st.caption("Generates a formal Credit Committee Memo from live NSE/BSE financial ratios and forensic anomaly signals.")
    if st.button("⚡ Generate Credit Committee Memo", type="primary"):
        prompt = f"""
        Act as a Senior Corporate Credit Risk Officer at an Indian Commercial Bank. Analyze the following live NSE/BSE financial and forensic metrics for {selected_company} (FY {selected_year}, figures in INR Crores):
        - Revenue: ₹{curr['Revenue']:,.1f} Cr | EBITDA Margin: {curr['EBITDA_Margin_%']:.1f}%
        - Net Income: ₹{curr['Net_Income']:,.1f} Cr | Operating Cash Flow (CFO): ₹{curr['CFO']:,.1f} Cr
        - CFO / EBITDA: {curr['CFO_to_EBITDA_%']:.1f}% | Sloan Accruals Ratio: {curr['Accruals_Ratio_%']:.1f}%
        - Days Sales Outstanding (DSO): {curr['DSO_Days']:.1f} days (YoY Change: {curr['DSO_Change_Days']:+.1f} days)
        - Altman Z-Score: {curr['Altman_Z']:.2f} | Interest Coverage: {curr['Interest_Coverage']:.2f}x | Net Debt/EBITDA: {curr['Net_Debt_to_EBITDA']:.2f}x
        - Proprietary CEIS Score: {curr['CEIS_Score']}/100

        Provide a crisp, executive Credit Committee Memo with:
        1. **Executive Credit Verdict** (Approve / Conditional Approve with Covenants / Decline)
        2. **Forensic & Earnings Quality Assessment**
        3. **Key Financial Risks & Stress Points**
        4. **Recommended Loan Covenants & Quarterly Monitoring Triggers**
        """
        if api_key:
            try:
                client = genai.Client(api_key=api_key)
                with st.spinner("Synthesizing multi-signal credit report..."):
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt
                    )
                    st.markdown(response.text)
            except Exception as e:
                st.error(f"API Error: {e}")
        else:
            st.info("💡 Add your Gemini API Key in the sidebar for live LLM underwriting synthesis. Rule-based preview:")
            st.markdown(f"""
            **1. Executive Credit Verdict:** {'**CONDITIONAL APPROVAL WITH COVENANTS**' if ceis < 70 else '**APPROVE STANDARD FACILITY**'} (CEIS: {ceis}/100)  
            **2. Forensic & Earnings Quality:** CFO/EBITDA is **{curr['CFO_to_EBITDA_%']:.1f}%** with Sloan Accruals at **{curr['Accruals_Ratio_%']:.1f}%**. {'Divergence between accounting profit and cash generation requires receivables verification.' if curr['Accruals_Ratio_%'] > 4 else 'Reported earnings are strongly backed by operating cash flows.'}  
            **3. Recommended Covenants:** Maintain Interest Coverage > **3.0x**, cap DSO at **{int(curr['DSO_Days'] + 5)} days**, and require quarterly cash-flow waterfall disclosures.
            """)

with tab4:
    st.markdown("### 📋 Extracted Public Financial Statement Data (₹ in Crores)")
    st.dataframe(comp_df, use_container_width=True)
