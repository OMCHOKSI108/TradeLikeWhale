import json
import os
import tempfile
from datetime import datetime
from io import BytesIO

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

import analytics
import data_loader
from strategy_schema import default_strategy_template, extract_values, merge_optimized, build_search_space
from backtester_v2 import run_backtest, backtest_for_optimization
from optimizer_v2 import optimize, neighborhood_stability, export_optimization_results


# --------------------------------------------------------------------------------------
# Export helpers
# --------------------------------------------------------------------------------------
def export_json(data: dict, filename: str = "strategy.json"):
    st.download_button(
        label="Download JSON",
        data=json.dumps(data, indent=2),
        file_name=filename,
        mime="application/json",
    )


def export_markdown(md: str, filename: str = "report.md"):
    st.download_button(
        label="Download Markdown",
        data=md,
        file_name=filename,
        mime="text/markdown",
    )


def render_strategy_report(result: dict) -> str:
    """Render a markdown summary for the strategy."""
    is_perf = result.get("in_sample", {}).get("performance", {})
    oos_perf = result.get("out_of_sample", {}).get("performance", {})
    val = result.get("validation", {})
    mc = result.get("monte_carlo", {})
    lines = [
        "# Strategy Backtest Report",
        "## Parameters",
        f"```json\n{json.dumps(result.get('parameters', {}), indent=2)}\n```",
        "## In-Sample Performance",
        f"- **Total Trades:** {is_perf.get('core', {}).get('total_trades', 0)}",
        f"- **CAGR (%):** {is_perf.get('core', {}).get('cagr', 0):.2f}",
        f"- **Sharpe:** {is_perf.get('core', {}).get('sharpe', 0):.2f}",
        f"- **Calmar:** {is_perf.get('core', {}).get('calmar', 0):.2f}",
        f"- **Max Drawdown (%):** {is_perf.get('core', {}).get('max_drawdown', 0):.2f}",
        "## Out-of-Sample Performance",
        f"- **Total Trades:** {oos_perf.get('core', {}).get('total_trades', 0)}",
        f"- **CAGR (%):** {oos_perf.get('core', {}).get('cagr', 0):.2f}",
        f"- **Sharpe:** {oos_perf.get('core', {}).get('sharpe', 0):.2f}",
        f"- **Calmar:** {oos_perf.get('core', {}).get('calmar', 0):.2f}",
        f"- **Max Drawdown (%):** {oos_perf.get('core', {}).get('max_drawdown', 0):.2f}",
        "## Validation",
        f"- **Passed:** {val.get('passed', False)}",
        f"- **Overfitting Warnings:** {len(val.get('overfitting', {}).get('warnings', []))}",
        "## Monte Carlo",
        f"- **Confidence Score:** {mc.get('confidence_score', 0):.2f}",
        f"- **Worst Drawdown:** {mc.get('worst_drawdown', {}).get('worst_drawdown', 0):.2f}",
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------------------
# Parameter UI helpers
# --------------------------------------------------------------------------------------
def render_parameter_controls(params: dict, show_optimize_toggles: bool = False):
    """Render editable parameter controls."""
    edited = {}
    for key, p in params.items():
        if show_optimize_toggles:
            opt = st.checkbox(f"Optimize {key}", value=p.get("optimize", False))
            p["optimize"] = opt
        # Input based on type
        val = p["value"]
        if isinstance(val, bool):
            new_val = st.checkbox(key, value=val)
        elif isinstance(val, int):
            if p.get("optimize", False) and show_optimize_toggles:
                col1, col2, col3 = st.columns(3)
                with col1:
                    new_val = st.number_input(key, value=val, step=1)
                with col2:
                    p["range"] = (st.number_input("Min", value=p.get("range", (val-10, val+10))[0], step=1),
                                   st.number_input("Max", value=p.get("range", (val-10, val+10))[1], step=1))
                with col3:
                    p["step"] = st.number_input("Step", value=p.get("step", 1), step=1)
            else:
                new_val = st.number_input(key, value=val, step=1)
        elif isinstance(val, float):
            if p.get("optimize", False) and show_optimize_toggles:
                col1, col2, col3 = st.columns(3)
                with col1:
                    new_val = st.number_input(key, value=val, step=0.01, format="%.4f")
                with col2:
                    p["range"] = (st.number_input("Min", value=p.get("range", (val-1.0, val+1.0))[0], step=0.01, format="%.4f"),
                                   st.number_input("Max", value=p.get("range", (val-1.0, val+1.0))[1], step=0.01, format="%.4f"))
                with col3:
                    p["step"] = st.number_input("Step", value=p.get("step", 0.1), step=0.01, format="%.4f")
            else:
                new_val = st.number_input(key, value=val, step=0.01, format="%.4f")
        else:
            new_val = st.text_input(key, str(val))
        p["value"] = new_val
        edited[key] = p
    return edited


# --------------------------------------------------------------------------------------
# Tab 1: Single Asset Backtest (new engine)
# --------------------------------------------------------------------------------------
def tab_single_backtest_v2():
    st.header("Single Asset Backtest (Institutional Engine)")
    symbols = data_loader.list_symbols()
    symbol = st.selectbox("Symbol", symbols, index=symbols.index("EURUSD") if "EURUSD" in symbols else 0)
    timeframe = st.selectbox("Timeframe", list(data_loader.TIMEFRAME_FOLDERS.keys()), index=0)
    # Date range
    min_ts, max_ts = data_loader.get_date_range(symbol, timeframe)
    start_date = st.date_input("Start date", value=min_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
    end_date = st.date_input("End date", value=max_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
    balance = st.number_input("Initial Equity", value=100.0, min_value=1.0, step=1.0)
    # Load default strategy template
    strategy = default_strategy_template()
    st.subheader("Strategy Parameters")
    params = render_parameter_controls(strategy["parameters"], show_optimize_toggles=False)
    if st.button("RUN BACKTEST"):
        df = data_loader.load_data_filtered(symbol, timeframe, datetime.combine(start_date, datetime.min.time()), datetime.combine(end_date, datetime.max.time()))
        with st.spinner("Running backtest..."):
            result = run_backtest(df, extract_values(params), initial_equity=balance)
        st.success("Backtest completed")
        # Metrics
        st.subheader("In-Sample Metrics")
        st.json(result["in_sample"]["performance"])
        st.subheader("Out-of-Sample Metrics")
        st.json(result["out_of_sample"]["performance"])
        # Validation
        st.subheader("Validation")
        st.json(result["validation"])
        # Monte Carlo
        if result.get("monte_carlo"):
            st.subheader("Monte Carlo")
            st.json(result["monte_carlo"])
        # Export
        report_md = render_strategy_report(result)
        export_json(result, filename=f"{symbol}_{timeframe}_strategy.json")
        export_markdown(report_md, filename=f"{symbol}_{timeframe}_report.md")


# --------------------------------------------------------------------------------------
# Tab 2: Multi-Asset Backtest (placeholder)
# --------------------------------------------------------------------------------------
def tab_multi_backtest_v2():
    st.header("Multi-Asset Backtest (Institutional Engine)")
    st.info("Multi-asset backtest with the new engine is not yet implemented. Use Single Asset tab per symbol.")


# --------------------------------------------------------------------------------------
# Tab 3: Strategy Optimizer (new engine)
# --------------------------------------------------------------------------------------
def tab_optimizer_v2():
    st.header("Strategy Optimizer (Institutional Engine)")
    symbols = data_loader.list_symbols()
    symbol = st.selectbox("Symbol", symbols, index=symbols.index("EURUSD") if "EURUSD" in symbols else 0)
    timeframe = st.selectbox("Timeframe", list(data_loader.TIMEFRAME_FOLDERS.keys()), index=0)
    min_ts, max_ts = data_loader.get_date_range(symbol, timeframe)
    start_date = st.date_input("Start date", value=min_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
    end_date = st.date_input("End date", value=max_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
    balance = st.number_input("Initial Equity", value=100.0, min_value=1.0, step=1.0)
    # Optimization settings
    mode = st.selectbox("Optimization Mode", ["random", "grid", "gradient"])
    n_iter = st.number_input("Iterations", value=1000, min_value=10, max_value=10000, step=10)
    metric = st.selectbox("Objective Metric", ["calmar", "sharpe", "cagr"])
    early_stopping = st.checkbox("Enable Early Stopping", value=True)
    # Load strategy template
    strategy = default_strategy_template()
    st.subheader("Strategy Parameters (set optimize=True for those to optimize)")
    params = render_parameter_controls(strategy["parameters"], show_optimize_toggles=True)
    if st.button("RUN OPTIMIZER"):
        df = data_loader.load_data_filtered(symbol, timeframe, datetime.combine(start_date, datetime.min.time()), datetime.combine(end_date, datetime.max.time()))
        with st.spinner("Running optimization..."):
            opt_result = optimize(
                df_is=df.iloc[:int(len(df)*0.8)],
                df_oos=df.iloc[int(len(df)*0.8):],
                strategy_params=params,
                backtest_func=backtest_for_optimization,
                mode=mode,
                n_iter=n_iter,
                metric=metric,
                early_stopping=early_stopping,
            )
        st.success("Optimization completed")
        # Show best params
        st.subheader("Best Parameters")
        st.json(opt_result["best_params"])
        # Show convergence
        st.subheader("Convergence")
        hist_df = pd.DataFrame(opt_result["optimization_history"])
        st.line_chart(hist_df.set_index("iteration")["score"])
        # Show top trials
        st.subheader("Top Trials")
        top = pd.DataFrame(opt_result["history"][:10])
        st.dataframe(top)
        # Export
        export_json(opt_result, filename="optimization_result.json")
        # Optional: neighborhood stability
        if st.button("Run Neighborhood Stability"):
            with st.spinner("Testing neighborhood stability..."):
                neigh = neighborhood_stability(
                    opt_result["best_params"],
                    params,
                    backtest_for_optimization,
                    df.iloc[:int(len(df)*0.8)],
                    df.iloc[int(len(df)*0.8):],
                    metric=metric,
                )
            st.json(neigh)


# --------------------------------------------------------------------------------------
# Tab 4: Correlation & Analytics (unchanged)
# --------------------------------------------------------------------------------------
def tab_analytics():
    st.header("Correlation & Analytics")
    symbols = data_loader.list_symbols()
    base_symbol = st.selectbox("Base Symbol", symbols, index=0)
    compare_symbols = st.multiselect("Comparison Universe", symbols, default=[s for s in symbols if s != base_symbol][:5])
    timeframe = st.selectbox("Timeframe", list(data_loader.TIMEFRAME_FOLDERS.keys()), index=0)
    min_ts, max_ts = data_loader.get_date_range(base_symbol, timeframe)
    start_date = st.date_input("Start date", value=min_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
    end_date = st.date_input("End date", value=max_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
    analytics.show_correlation_matrix([base_symbol] + compare_symbols, timeframe, start_date, end_date)
    analytics.show_rolling_correlation(base_symbol, compare_symbols, timeframe, start_date, end_date)
    analytics.show_volatility_comparison([base_symbol] + compare_symbols, timeframe, start_date, end_date)


# --------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------
def main():
    st.set_page_config(layout="wide", page_title="Institutional Quant Backtesting & Analytics")
    st.sidebar.title("Navigation")
    tab = st.sidebar.selectbox(
        "Choose Tab",
        ["Single Asset Backtest", "Multi-Asset Backtest", "Strategy Optimizer", "Correlation & Analytics"],
    )
    if tab == "Single Asset Backtest":
        tab_single_backtest_v2()
    elif tab == "Multi-Asset Backtest":
        tab_multi_backtest_v2()
    elif tab == "Strategy Optimizer":
        tab_optimizer_v2()
    elif tab == "Correlation & Analytics":
        tab_analytics()


if __name__ == "__main__":
    main()
