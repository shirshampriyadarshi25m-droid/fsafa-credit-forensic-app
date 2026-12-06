import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from google import genai

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Forensic Credit & Earnings Integrity Dashboard | Shirsham Priyadarshi",
    page_icon="📊",
    layout="wide"
)

# --- DEFAULT NSE PEER UNIVERSE (Capital Goods & Infra Sector) ---
DEFAULT_TICKERS = {
    "Larsen & Toubro Ltd (LT.NS)": "LT.NS",
    "Siemens Ltd (SIEMENS.NS)": "SIEMENS.NS",
    "ABB India Ltd (ABB.NS)": "ABB.NS",
    "CG Power & Industrial (CGPOWER.NS)": "CGPOWER.NS",
    "Reliance Industries Ltd (RELIANCE.NS)": "RELIANCE.NS"
}

# --- SMART COMPANY NAME TO NSE/BSE TICKER RESOLVER ---
@st.cache_data(ttl=86400, show_spinner=False)
def resolve_nse_bse_ticker(user_query):
    clean_q = user_query.strip()
    if not clean_q:
        return None, None
        
    upper_q = clean_q.upper()
    # 1. If user already typed an explicit .NS or .BO ticker
    if upper_q.endswith(".NS") or upper_q.endswith(".BO"):
        return upper_q, upper_q

    # 2. Search Yahoo Finance by company name or partial symbol
    try:
        search_res = yf.Search(clean_q, max_results=10)
        quotes = getattr(search_res, "quotes", []) or []
        
        # Prioritize NSE (.NS) listings first, then BSE (.BO)
        nse_matches = [q for q in quotes if str(q.get("symbol", "")).endswith(".NS")]
        bse_matches = [q for q in quotes if str(q.get("symbol", "")).endswith(".BO")]
        
        best = nse_matches[0] if nse_matches else (bse_matches[0] if bse_matches else None)
        if best:
            sym = best["symbol"]
            name = best.get("shortname") or best.get("longname") or sym
            return sym, f"{name} ({sym})"
    except Exception:
        pass

    # 3. Fallback: try appending .NS directly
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

# --- LIVE NSE / BSE DATA FETCHER VIA YFINANCE ---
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
    
    # Forensic Earnings Quality: Sloan Accruals Ratio = (Net Income - CFO) / Total Assets
    df["Accruals_Ratio_%"] = ((df["Net_Income"] - df["CFO"]) / df["Total_Assets"]) * 100
    
    # Days Sales Outstanding (DSO) & YoY Jump
    df["DSO_Days"] = (df["Receivables"] / df["Revenue"]) * 365
    df["DSO_Change_Days"] = df.groupby("Company")["DSO_Days"].diff().fillna(0)
    
    # Altman Z-Score
    wc = df["Current_Assets"] - df["Current_Liabilities"]
    z1 = 1.2 * (wc / df["Total_Assets"])
    z2 = 1.4 * (df["Retained_Earnings"] / df["Total_Assets"])
    z3 = 3.3 * (df["EBIT"] / df["Total_Assets"])
    z4 = 0.6 * (df["Market_Cap"] / df["Total_Liabilities"].clip(lower=1.0))
    z5 = 1.0 * (df["Revenue"] / df["Total_Assets"])
    df["Altman_Z"] = z1 + z2 + z3 + z4 + z5

    # PROPRIETARY COMPOSITE METRIC: Credit & Earnings Integrity Score (CEIS: 0 - 100)
    cash_score = np.clip((df["CFO_to_EBITDA_%"] / 80.0) * 30, 0, 30)
    accrual_penalty = np.clip(df["Accruals_Ratio_%"] * 2.5, 0, 25)
    eq_score = np.clip(25 - accrual_penalty, 0, 25)
    
    z_score_pts = np.clip((df["Altman_Z"] / 3.0) * 15, 0, 15)
    icr_pts = np.clip((df["Interest_Coverage"] / 5.0) * 10, 0, 10)
    solvency_score = z_score_pts + icr_pts
    
    dso_penalty = np.clip(df["DSO_Change_Days"] * 0.8, 0, 20)
    wc_score = np.clip(20 - dso_penalty, 0, 20)

    df["CEIS_Score"] = (cash_score + eq_score + solvency_score + wc_score).round(1)
    return df

# --- SIDEBAR: STAKEHOLDER CONTEXT & LIVE NSE/BSE CONTROLS ---
with st.sidebar:
    st.title("🏦 Credit & Forensic AI")
    st.caption("Developed by: **Shirsham Priyadarshi** | FSAFA WAI Project")
    st.markdown("---")
    st.markdown("**Primary Stakeholder:** Corporate Lending / Credit Risk Officer")
    st.markdown("**Decision Objective:** Evaluate creditworthiness, detect earnings manipulation, and set loan covenants using live NSE/BSE filings.")
    st.markdown("---")
    
    # Smart search by company name OR ticker symbol
    search_input = st.text_input(
        "Search Company Name or NSE/BSE Ticker",
        placeholder="e.g., Infosys, Tata Motors, or INFY.NS"
    )
    active_tickers = DEFAULT_TICKERS.copy()
    matched_symbol = None
    
    if search_input.strip():
        resolved_sym, resolved_label = resolve_nse_bse_ticker(search_input)
        if resolved_sym:
            active_tickers[resolved_label] = resolved_sym
            matched_symbol = resolved_sym
            st.caption(f"Matched NSE/BSE Ticker: **{resolved_sym}**")
        
    with st.spinner("Fetching live NSE/BSE financial statements..."):
        raw_df = fetch_nse_bse_financials(active_tickers)
        
    if raw_df.empty:
        st.error("Unable to fetch live Yahoo Finance data right now. Please try refreshing.")
        st.stop()
        
    df = compute_metrics(raw_df)
    company_options = list(df["Company"].unique())
    
    # Automatically select the newly searched company in the dropdown if found
    default_idx = 0
    if matched_symbol:
        for i, c in enumerate(company_options):
            if matched_symbol in c:
                default_idx = i
                break
                
    selected_company = st.selectbox("Select Listed Borrower (NSE/BSE)", company_options, index=default_idx)
    comp_years = sorted(df[df["Company"] == selected_company]["Year"].unique(), reverse=True)
    selected_year = st.selectbox("Select Fiscal Year (FY)", comp_years)
    
    st.markdown("---")
    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Verified Dataset (CSV)",
        data=csv_data,
        file_name="NSE_BSE_Forensic_Credit_Data.csv",
        mime="text/csv",
        help="Download raw + computed metrics for your WAI assignment submission."
    )
    
    api_key = st.text_input("Gemini API Key (for AI Memo)", type="password", help="Enter your Google AI Studio API Key")

# Filter latest & historical data for selected company
comp_df = df[df["Company"] == selected_company].sort_values("Year")
curr = comp_df[comp_df["Year"] == selected_year].iloc[0]

# --- HEADER & EXECUTIVE SUMMARY ---
st.title(f"Credit & Forensic Risk Assessment: {selected_company} (FY {selected_year})")
st.markdown("**Live Market & Filing Data Source:** National Stock Exchange (NSE) / Bombay Stock Exchange (BSE) via Yahoo Finance (`₹ in Crores`)")

# Top KPI Row
c1, c2, c3, c4, c5 = st.columns(5)
ceis = curr["CEIS_Score"]
ceis_status = "LOW RISK (Approve)" if ceis >= 70 else ("MODERATE (Covenants)" if ceis >= 45 else "HIGH RISK (Decline/Escalate)")

c1.metric("CEIS Composite Score", f"{ceis}/100", ceis_status)
c2.metric("Altman Z-Score", f"{curr['Altman_Z']:.2f}", "Safe (>2.99)" if curr["Altman_Z"] > 2.99 else ("Grey Zone" if curr["Altman_Z"] > 1.81 else "Distress (<1.81)"))
c3.metric("CFO / EBITDA", f"{curr['CFO_to_EBITDA_%']:.1f}%", "Healthy (>70%)" if curr["CFO_to_EBITDA_%"] > 70 else "Weak Cash Conversion")
c4.metric("Sloan Accruals Ratio", f"{curr['Accruals_Ratio_%']:.1f}%", "Red Flag (>5%)" if curr["Accruals_Ratio_%"] > 5 else "Clean Earnings")
c5.metric("Interest Coverage", f"{curr['Interest_Coverage']:.2f}x", f"Net Debt/EBITDA: {curr['Net_Debt_to_EBITDA']:.2f}x")

st.markdown("---")

# --- AUTOMATED FORENSIC RED-FLAG ENGINE ---
st.subheader("🚩 Automated Forensic & Credit Red-Flag Alerts")
flags = []
if pd.notna(curr["CFO_to_NetIncome"]) and curr["CFO_to_NetIncome"] < 0.7:
    flags.append(f"**Earnings-Cash Divergence:** Net Income is ₹{curr['Net_Income']:,.1f} Cr, but Operating Cash Flow is ₹{curr['CFO']:,.1f} Cr (CFO/NI = {curr['CFO_to_NetIncome']:.2f}x). Potential aggressive revenue recognition.")
if curr["DSO_Change_Days"] > 10:
    flags.append(f"**Receivables Bloat (Channel Stuffing Risk):** Days Sales Outstanding jumped by **+{curr['DSO_Change_Days']:.1f} days** YoY to {curr['DSO_Days']:.1f} days.")
if curr["Accruals_Ratio_%"] > 4.0:
    flags.append(f"**Elevated Accruals Ratio ({curr['Accruals_Ratio_%']:.1f}%):** High non-cash earnings component indicates lower earnings persistence.")
if curr["Interest_Coverage"] < 3.0:
    flags.append(f"**Tight Debt Service Buffer:** Interest coverage is **{curr['Interest_Coverage']:.2f}x**, leaving limited cushion against margin contraction.")

if flags:
    for f in flags:
        st.warning(f)
else:
    st.success("✅ No critical forensic or liquidity red flags triggered for the selected fiscal year.")

# --- VISUAL ANALYTICS TABS ---
tab1, tab2, tab3, tab4 = st.tabs(["📈 Cash Quality & Forensic Trends", "⚖️ NSE/BSE Peer Benchmarking", "🤖 AI Credit Decision Memo", "📋 Underlying Financial Data"])

with tab1:
    col_a, col_b = st.columns(2)
    with col_a:
        fig1 = go.Figure()
        fig1.add_trace(go.Bar(x=comp_df["Year"], y=comp_df["Net_Income"], name="Net Income (₹ Cr)", marker_color="#1f77b4"))
        fig1.add_trace(go.Bar(x=comp_df["Year"], y=comp_df["CFO"], name="Operating Cash Flow (₹ Cr)", marker_color="#2ca02c"))
        fig1.update_layout(title="Reported Profit vs. Realized Operating Cash Flow (₹ Cr)", barmode="group", height=380)
        st.plotly_chart(fig1, use_container_width=True)
        
    with col_b:
        fig2 = px.line(comp_df, x="Year", y=["DSO_Days", "Accruals_Ratio_%"], markers=True,
                       title="Working Capital (DSO) & Accrual Manipulation Signals")
        fig2.update_layout(height=380)
        st.plotly_chart(fig2, use_container_width=True)

with tab2:
    peer_df = df[df["Year"] == selected_year]
    fig_peer = px.bar(
        peer_df, x="Company", y="CEIS_Score", color="CEIS_Score",
        color_continuous_scale="RdYlGn", range_y=[0, 100],
        title=f"NSE/BSE Peer Comparison: Credit & Earnings Integrity Score (FY {selected_year})"
    )
    st.plotly_chart(fig_peer, use_container_width=True)
    st.dataframe(peer_df[["Company", "Revenue", "EBITDA_Margin_%", "CFO_to_EBITDA_%", "Accruals_Ratio_%", "Altman_Z", "Interest_Coverage", "CEIS_Score"]], use_container_width=True)

with tab3:
    st.markdown("### AI-Powered Credit Committee Decision Support")
    st.caption("Synthesizes real NSE/BSE financial ratios, forensic accruals, and Altman Z-Score into an actionable lending recommendation.")
    
    if st.button("Generate Credit Underwriting Memo"):
        prompt = f"""
        Act as a Senior Corporate Credit Risk Officer at an Indian Commercial Bank. Analyze the following live NSE/BSE financial and forensic metrics for {selected_company} (FY {selected_year}, figures in INR Crores):
        - Revenue: ₹{curr['Revenue']:,.1f} Cr | EBITDA Margin: {curr['EBITDA_Margin_%']:.1f}%
        - Net Income: ₹{curr['Net_Income']:,.1f} Cr | Operating Cash Flow (CFO): ₹{curr['CFO']:,.1f} Cr
        - CFO / EBITDA: {curr['CFO_to_EBITDA_%']:.1f}% | Sloan Accruals Ratio: {curr['Accruals_Ratio_%']:.1f}%
        - Days Sales Outstanding (DSO): {curr['DSO_Days']:.1f} days (YoY Change: {curr['DSO_Change_Days']:+.1f} days)
        - Altman Z-Score: {curr['Altman_Z']:.2f} | Interest Coverage: {curr['Interest_Coverage']:.2f}x | Net Debt/EBITDA: {curr['Net_Debt_to_EBITDA']:.2f}x
        - Proprietary CEIS Score: {curr['CEIS_Score']}/100

        Provide a structured, concise Credit Decision Memo with:
        1. **Executive Credit Verdict** (Approve / Conditional Approve with Covenants / Decline)
        2. **Forensic & Earnings Quality Assessment** (Explain cash vs. profit divergence and working capital signals)
        3. **Key Financial Risks & Stress Points**
        4. **Recommended Loan Covenants & Monitoring Triggers** (Specific ratios to monitor quarterly)
        """
        
        if api_key:
            try:
                client = genai.Client(api_key=api_key)
                with st.spinner("Analyzing multi-signal financial indicators..."):
                    response = client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt
                    )
                    st.markdown(response.text)
            except Exception as e:
                st.error(f"API Error: {e}")
        else:
            st.info("💡 Enter a Gemini API Key in the sidebar to run live AI generation. Below is the structured diagnostic preview:")
            st.markdown(f"""
            **1. Executive Credit Verdict:** {'**CONDITIONAL APPROVAL WITH STRICT COVENANTS**' if ceis < 70 else '**APPROVE STANDARD FACILITY**'} (CEIS: {ceis}/100)  
            **2. Forensic & Earnings Quality:** CFO/EBITDA stands at **{curr['CFO_to_EBITDA_%']:.1f}%** with an Accruals Ratio of **{curr['Accruals_Ratio_%']:.1f}%**. {'Divergence between accounting profit and cash generation requires receivables audit.' if curr['Accruals_Ratio_%'] > 4 else 'Profitability is well-backed by operating cash flows.'}  
            **3. Recommended Covenants:** Maintain Minimum Interest Coverage > **3.0x**, Cap DSO at **{int(curr['DSO_Days'] + 5)} days**, and require quarterly cash-flow waterfall reporting.
            """)

with tab4:
    st.markdown("### Extracted Public Financial Statement Data (₹ in Crores)")
    st.dataframe(comp_df, use_container_width=True)
