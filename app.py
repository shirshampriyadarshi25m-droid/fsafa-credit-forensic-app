import os
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from google import genai

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Forensic Credit & Earnings Integrity Dashboard",
    page_icon="📊",
    layout="wide"
)

# --- CUSTOM STYLING ---
st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        border-left: 5px solid #1f77b4;
        padding: 15px;
        border-radius: 6px;
        margin-bottom: 10px;
    }
    .risk-high { border-left-color: #d62728 !important; }
    .risk-med  { border-left-color: #ff7f0e !important; }
    .risk-low  { border-left-color: #2ca02c !important; }
</style>
""", unsafe_allow_html=True)

# --- SAMPLE VERIFIED DATASET (Replace/Expand with your NSE/BSE Screener CSV) ---
@st.cache_data
def load_financial_data():
    if os.path.exists("data/company_financials.csv"):
        return pd.read_csv("data/company_financials.csv")
    
    # Built-in fallback dataset (INR Crores) for immediate deployment testing
    data = [
        {"Company": "Alpha Infra Ltd", "Year": 2022, "Revenue": 4200, "EBITDA": 630, "EBIT": 510, "Net_Income": 310, "CFO": 290, "Total_Assets": 5100, "Current_Assets": 2400, "Current_Liabilities": 1600, "Total_Debt": 1800, "Retained_Earnings": 1400, "Market_Cap": 4800, "Interest_Expense": 145, "Receivables": 950, "Inventory": 620},
        {"Company": "Alpha Infra Ltd", "Year": 2023, "Revenue": 4850, "EBITDA": 710, "EBIT": 575, "Net_Income": 360, "CFO": 210, "Total_Assets": 5900, "Current_Assets": 2950, "Current_Liabilities": 1950, "Total_Debt": 2250, "Retained_Earnings": 1680, "Market_Cap": 5100, "Interest_Expense": 185, "Receivables": 1280, "Inventory": 790},
        {"Company": "Alpha Infra Ltd", "Year": 2024, "Revenue": 5600, "EBITDA": 840, "EBIT": 680, "Net_Income": 445, "CFO": 145, "Total_Assets": 6950, "Current_Assets": 3650, "Current_Liabilities": 2450, "Total_Debt": 2850, "Retained_Earnings": 2010, "Market_Cap": 4900, "Interest_Expense": 245, "Receivables": 1720, "Inventory": 980},
        
        {"Company": "Beacon Engineering Ltd", "Year": 2022, "Revenue": 3800, "EBITDA": 610, "EBIT": 520, "Net_Income": 340, "CFO": 390, "Total_Assets": 4100, "Current_Assets": 2100, "Current_Liabilities": 1100, "Total_Debt": 750, "Retained_Earnings": 1900, "Market_Cap": 6200, "Interest_Expense": 65, "Receivables": 680, "Inventory": 510},
        {"Company": "Beacon Engineering Ltd", "Year": 2023, "Revenue": 4300, "EBITDA": 710, "EBIT": 610, "Net_Income": 410, "CFO": 465, "Total_Assets": 4550, "Current_Assets": 2380, "Current_Liabilities": 1200, "Total_Debt": 680, "Retained_Earnings": 2250, "Market_Cap": 7400, "Interest_Expense": 58, "Receivables": 740, "Inventory": 540},
        {"Company": "Beacon Engineering Ltd", "Year": 2024, "Revenue": 4950, "EBITDA": 840, "EBIT": 730, "Net_Income": 495, "CFO": 550, "Total_Assets": 5100, "Current_Assets": 2720, "Current_Liabilities": 1320, "Total_Debt": 600, "Retained_Earnings": 2680, "Market_Cap": 8900, "Interest_Expense": 50, "Receivables": 810, "Inventory": 590},
    ]
    return pd.DataFrame(data)

# --- FINANCIAL & FORENSIC CALCULATIONS ---
def compute_metrics(df):
    df = df.sort_values(["Company", "Year"]).copy()
    
    # Core Ratios
    df["EBITDA_Margin_%"] = (df["EBITDA"] / df["Revenue"]) * 100
    df["Interest_Coverage"] = df["EBIT"] / df["Interest_Expense"]
    df["Net_Debt_to_EBITDA"] = df["Total_Debt"] / df["EBITDA"]
    df["CFO_to_EBITDA_%"] = (df["CFO"] / df["EBITDA"]) * 100
    df["CFO_to_NetIncome"] = df["CFO"] / df["Net_Income"]
    
    # Forensic Earnings Quality: Sloan Accruals Ratio = (Net Income - CFO) / Total Assets
    df["Accruals_Ratio_%"] = ((df["Net_Income"] - df["CFO"]) / df["Total_Assets"]) * 100
    
    # Days Sales Outstanding (DSO) & YoY Jump (Receivables Inflation Red Flag)
    df["DSO_Days"] = (df["Receivables"] / df["Revenue"]) * 365
    df["DSO_Change_Days"] = df.groupby("Company")["DSO_Days"].diff().fillna(0)
    
    # Altman Z-Score (Manufacturing / Non-Financial)
    wc = df["Current_Assets"] - df["Current_Liabilities"]
    total_liab = df["Total_Assets"] - df["Retained_Earnings"] # Proxy if Total Liabilities not separate
    z1 = 1.2 * (wc / df["Total_Assets"])
    z2 = 1.4 * (df["Retained_Earnings"] / df["Total_Assets"])
    z3 = 3.3 * (df["EBIT"] / df["Total_Assets"])
    z4 = 0.6 * (df["Market_Cap"] / total_liab.clip(lower=1))
    z5 = 1.0 * (df["Revenue"] / df["Total_Assets"])
    df["Altman_Z"] = z1 + z2 + z3 + z4 + z5

    # PROPRIETARY COMPOSITE METRIC: Credit & Earnings Integrity Score (CEIS: 0 - 100)
    # 1. Cash Conversion Pillar (30 pts)
    cash_score = np.clip((df["CFO_to_EBITDA_%"] / 80.0) * 30, 0, 30)
    # 2. Earnings Quality / Low Accruals Pillar (25 pts)
    accrual_penalty = np.clip(df["Accruals_Ratio_%"] * 2.5, 0, 25)
    eq_score = np.clip(25 - accrual_penalty, 0, 25)
    # 3. Distress & Solvency Pillar (25 pts)
    z_score_pts = np.clip((df["Altman_Z"] / 3.0) * 15, 0, 15)
    icr_pts = np.clip((df["Interest_Coverage"] / 5.0) * 10, 0, 10)
    solvency_score = z_score_pts + icr_pts
    # 4. Working Capital Discipline Pillar (20 pts)
    dso_penalty = np.clip(df["DSO_Change_Days"] * 0.8, 0, 20)
    wc_score = np.clip(20 - dso_penalty, 0, 20)

    df["CEIS_Score"] = (cash_score + eq_score + solvency_score + wc_score).round(1)
    return df

# --- SIDEBAR: STAKEHOLDER CONTEXT & CONTROLS ---
with st.sidebar:
    st.title("🏦 Credit & Forensic AI")
    st.caption("Developed by: **[Your Name]** | FSAFA WAI Project")
    st.markdown("---")
    st.markdown("**Primary Stakeholder:** Corporate Lending / Credit Risk Officer")
    st.markdown("**Decision Objective:** Evaluate creditworthiness, detect earnings manipulation, and set loan covenants.")
    st.markdown("---")
    
    raw_df = load_financial_data()
    df = compute_metrics(raw_df)
    
    selected_company = st.selectbox("Select Borrower Entity", df["Company"].unique())
    selected_year = st.selectbox("Select Assessment Year", sorted(df["Year"].unique(), reverse=True))
    
    st.markdown("---")
    uploaded_file = st.file_uploader("Upload Custom Financials (CSV)", type=["csv"])
    if uploaded_file:
        df = compute_metrics(pd.read_csv(uploaded_file))
        st.success("Custom dataset loaded!")

    api_key = st.text_input("Gemini API Key (for AI Memo)", type="password", help="Enter your Google AI Studio API Key")

# Filter latest & historical data for selected company
comp_df = df[df["Company"] == selected_company].sort_values("Year")
curr = comp_df[comp_df["Year"] == selected_year].iloc[0]

# --- HEADER & EXECUTIVE SUMMARY ---
st.title(f"Credit & Forensic Risk Assessment: {selected_company} ({selected_year})")
st.markdown(f"**Decision Context:** Assessing repayment capacity, cash conversion quality, and accounting red flags for senior debt underwriting.")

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
if curr["CFO_to_NetIncome"] < 0.7:
    flags.append(f"**Earnings-Cash Divergence:** Net Income is ₹{curr['Net_Income']} Cr, but Operating Cash Flow is only ₹{curr['CFO']} Cr (CFO/NI = {curr['CFO_to_NetIncome']:.2f}x). Potential aggressive revenue recognition.")
if curr["DSO_Change_Days"] > 10:
    flags.append(f"**Receivables Bloat (Channel Stuffing Risk):** Days Sales Outstanding jumped by **+{curr['DSO_Change_Days']:.1f} days** YoY to {curr['DSO_Days']:.1f} days.")
if curr["Accruals_Ratio_%"] > 4.0:
    flags.append(f"**Elevated Accruals Ratio ({curr['Accruals_Ratio_%']:.1f}%):** High non-cash earnings component indicates lower earnings persistence.")
if curr["Interest_Coverage"] < 3.0:
    flags.append(f"**Tight Debt Service Buffer:** Interest coverage has compressed to **{curr['Interest_Coverage']:.2f}x**, leaving limited cushion against rate hikes or margin contraction.")

if flags:
    for f in flags:
        st.warning(f)
else:
    st.success("✅ No critical forensic or liquidity red flags triggered for the selected period.")

# --- VISUAL ANALYTICS TABS ---
tab1, tab2, tab3 = st.tabs(["📈 Cash Quality & Forensic Trends", "⚖️ Peer Benchmarking", "🤖 AI Credit Decision Memo"])

with tab1:
    col_a, col_b = st.columns(2)
    with col_a:
        fig1 = go.Figure()
        fig1.add_trace(go.Bar(x=comp_df["Year"], y=comp_df["Net_Income"], name="Net Income (₹ Cr)", marker_color="#1f77b4"))
        fig1.add_trace(go.Bar(x=comp_df["Year"], y=comp_df["CFO"], name="Operating Cash Flow (₹ Cr)", marker_color="#2ca02c"))
        fig1.update_layout(title="Earnings vs. Cash Realization Trend", barmode="group", height=380)
        st.plotly_chart(fig1, use_container_width=True)
        
    with col_b:
        fig2 = px.line(comp_df, x="Year", y=["DSO_Days", "Accruals_Ratio_%"], markers=True,
                       title="Working Capital & Accrual Manipulation Signals")
        fig2.update_layout(height=380)
        st.plotly_chart(fig2, use_container_width=True)

with tab2:
    peer_df = df[df["Year"] == selected_year]
    fig_peer = px.bar(
        peer_df, x="Company", y="CEIS_Score", color="CEIS_Score",
        color_continuous_scale="RdYlGn", range_y=[0, 100],
        title=f"Peer Comparison: Credit & Earnings Integrity Score ({selected_year})"
    )
    st.plotly_chart(fig_peer, use_container_width=True)
    st.dataframe(peer_df[["Company", "Revenue", "EBITDA_Margin_%", "CFO_to_EBITDA_%", "Accruals_Ratio_%", "Altman_Z", "Interest_Coverage", "CEIS_Score"]], use_container_width=True)

with tab3:
    st.markdown("### AI-Powered Credit Committee Decision Support")
    st.caption("Synthesizes financial ratios, forensic accruals, and Altman Z-Score into an actionable lending recommendation.")
    
    if st.button("Generate Credit Underwriting Memo"):
        prompt = f"""
        Act as a Senior Corporate Credit Risk Officer. Analyze the following financial and forensic metrics for {selected_company} (FY {selected_year}):
        - Revenue: ₹{curr['Revenue']} Cr | EBITDA Margin: {curr['EBITDA_Margin_%']:.1f}%
        - Net Income: ₹{curr['Net_Income']} Cr | Operating Cash Flow (CFO): ₹{curr['CFO']} Cr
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
            st.info("💡 Enter a Gemini API Key in the sidebar to run live AI generation. Below is the structured rule-based diagnostic preview:")
            st.markdown(f"""
            **1. Executive Credit Verdict:** {'**CONDITIONAL APPROVAL WITH STRICT COVENANTS**' if ceis < 70 else '**APPROVE STANDARD FACILITY**'} (CEIS: {ceis}/100)  
            **2. Forensic & Earnings Quality:** CFO/EBITDA stands at **{curr['CFO_to_EBITDA_%']:.1f}%** with an Accruals Ratio of **{curr['Accruals_Ratio_%']:.1f}%**. {'Divergence between accounting profit and cash generation requires receivables audit.' if curr['Accruals_Ratio_%'] > 4 else 'Profitability is well-backed by operating cash flows.'}  
            **3. Recommended Covenants:** Maintain Minimum Interest Coverage > **3.0x**, Cap DSO at **{int(curr['DSO_Days'] + 5)} days**, and require quarterly cash-flow waterfall reporting.
            """)
