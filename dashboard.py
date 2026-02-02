
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
from pathlib import Path

# Page Config
st.set_page_config(
    page_title="Autonomous Trading Bot Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Constants
REPORTS_DIR = Path("reports")
RESULTS_FILE = REPORTS_DIR / "final_strategy_results_all.json"

# Header
st.title("🤖 Autonomous Forex Trading Bot")
st.markdown("### 🚀 Strategy Optimization & Performance Dashboard")

# sidebar
st.sidebar.header("Configuration")

# Load Data
@st.cache_data
def load_optimization_results():
    if not RESULTS_FILE.exists():
        return None
    with open(RESULTS_FILE, "r") as f:
        return json.load(f)

results = load_optimization_results()

if results:
    # Sidebar Selector
    symbols = list(results.keys())
    selected_symbol = st.sidebar.selectbox("Select Symbol", symbols)
    
    # Get Data for Symbol
    data = results[selected_symbol]
    best_params = data.get("best_params", {})
    best_profit = data.get("best_profit", 0)
    
    # --- KPI Row ---
    st.markdown("---")
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    
    kpi1.metric("Selected Symbol", selected_symbol)
    kpi1.caption(f"Timeframe: {data.get('timeframe', '15min')}")
    
    kpi2.metric("Projected Profit", f"${best_profit:,.2f}")
    kpi2.caption("Based on last 5000 candles")
    
    kpi3.metric("Strategy Name", data.get("strategy_name", "Ensemble"))
    kpi4.metric("Optimization Trials", data.get("trials", 0))

    # --- Weights & Params ---
    st.markdown("#### e Strategy Configuration")
    
    col_left, col_right = st.columns([1, 1])
    
    with col_left:
        st.subheader("Signal Weights")
        # Extract weights
        weights = {k: v for k, v in best_params.items() if k.startswith('w_')}
        
        if weights:
            df_weights = pd.DataFrame({
                'Signal': list(weights.keys()),
                'Weight': list(weights.values())
            })
            fig = px.pie(df_weights, values='Weight', names='Signal', hole=0.4, 
                         color_discrete_sequence=px.colors.sequential.RdBu)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("No weights found.")

    with col_right:
        st.subheader("Optimized Parameters")
        # Filter out weights to show only other params
        other_params = {k: v for k, v in best_params.items() if not k.startswith('w_')}
        st.json(other_params)

    # --- Comparison Chart ---
    st.markdown("---")
    st.subheader("🏆 Symbol Performance Comparison")
    
    # Prepare comparison data
    comp_data = []
    for sym, res in results.items():
        comp_data.append({
            "Symbol": sym,
            "Profit": res.get("best_profit", 0)
        })
    
    df_comp = pd.DataFrame(comp_data).sort_values("Profit", ascending=False)
    
    fig_bar = px.bar(
        df_comp, 
        x="Symbol", 
        y="Profit", 
        color="Profit",
        color_continuous_scale="Viridis",
        title="Projected Profit by Symbol"
    )
    st.plotly_chart(fig_bar, use_container_width=True)

else:
    st.error(f"Results file not found at {RESULTS_FILE}. Please run optimization first.")
    st.code("python run.py final")

# --- Optional Portfolio Section ---
st.markdown("---")
if st.checkbox("Show Historical Portfolio Backtest (If Available)"):
    try:
        equity_df = pd.read_csv(REPORTS_DIR / "portfolio_equity.csv")
        st.subheader("📈 Portfolio Equity Curve")
        fig_eq = px.line(equity_df, x='step', y='equity', title='Account Growth Over Time')
        st.plotly_chart(fig_eq, use_container_width=True)
    except FileNotFoundError:
        st.info("No historical portfolio backtest found. Run `python run.py backtest-portfolio`.")

    # --- Trade History Section ---
    trades_file = REPORTS_DIR / "portfolio_trades.csv"
    if trades_file.exists():
        st.subheader("📜 Trade History")
        trades_df = pd.read_csv(trades_file)
        
        # DataFrame Preview
        st.dataframe(trades_df.tail(10))  # Show last 10 trades
        st.caption(f"Total Trades: {len(trades_df)}")

        # Download Button
        csv_data = trades_df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download Trade History (CSV)",
            data=csv_data,
            file_name="portfolio_trades.csv",
            mime="text/csv",
        )

