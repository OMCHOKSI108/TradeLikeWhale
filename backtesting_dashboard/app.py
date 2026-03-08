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

from backtester import run_backtest, backtest_for_optimization
from optimizer import optimize, neighborhood_stability, export_optimization_results
from config import default_strategy_template, extract_values, merge_optimized, build_search_space, setup_logging
from config.data_loader import (
    list_symbols,
    resolve_symbol_cached,
    get_date_range,
    load_data_filtered,
    load_multiple_symbols,
    get_data_metadata,
    validate_symbol_timeframe,
)

# Initialize logging
setup_logging()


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
    """Render a markdown summary for strategy."""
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
# Parameter UI helpers with dynamic date range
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


def render_symbol_selector():
    """Symbol selector with resolution feedback."""
    symbols = list_symbols()
    user_symbol = st.selectbox("Symbol", symbols, index=0)
    resolved = resolve_symbol_cached(user_symbol)
    if resolved and resolved != user_symbol:
        st.info(f"✅ Resolved '{user_symbol}' → '{resolved}'")
    elif not resolved:
        st.error(f"❌ Symbol '{user_symbol}' not found in data")
    return resolved


def render_date_range_picker(symbol: str, timeframe_key: str):
    """Date range picker with dynamic bounds and coverage info."""
    try:
        min_ts, max_ts = get_date_range(symbol, timeframe_key)
        # Display coverage
        st.info(f"📊 Data available: **{min_ts.date()}** → **{max_ts.date()}** ({(max_ts - min_ts).days + 1} days)")
        # Date pickers
        start_date = st.date_input("Start date", value=min_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
        end_date = st.date_input("End date", value=max_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
        # Auto-adjust if user selects out-of-range
        if start_date < min_ts.date():
            st.warning(f"⚠️ Adjusted start date from {start_date} to {min_ts.date()} (data start)")
            start_date = min_ts.date()
        if end_date > max_ts.date():
            st.warning(f"⚠️ Adjusted end date from {end_date} to {max_ts.date()} (data end)")
            end_date = max_ts.date()
        return datetime.combine(start_date, datetime.min.time()), datetime.combine(end_date, datetime.max.time())
    except Exception as e:
        st.error(f"❌ Could not load date range: {e}")
        return None, None


# --------------------------------------------------------------------------------------
# Tab 1: Single Asset Backtest (new engine)
# --------------------------------------------------------------------------------------
def tab_single_backtest_v2():
    st.header("Single Asset Backtest (Institutional Engine)")
    symbol = render_symbol_selector()
    if not symbol:
        st.stop()
    timeframe = st.selectbox("Timeframe", list(config.data_loader.TIMEFRAME_FOLDERS.keys()), index=0)
    # Dynamic date range
    date_range = render_date_range_picker(symbol, timeframe)
    if date_range[0] is None:
        st.stop()
    start_date, end_date = date_range
    balance = st.number_input("Initial Equity", value=100.0, min_value=1.0, step=1.0)
    # Load default strategy template
    strategy = default_strategy_template()
    st.subheader("Strategy Parameters")
    params = render_parameter_controls(strategy["parameters"], show_optimize_toggles=False)
    if st.button("RUN BACKTEST"):
        df = load_data_filtered(symbol, timeframe, start_date, end_date)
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
# Tab 2: Multi-Asset Backtest (new engine)
# --------------------------------------------------------------------------------------
def tab_multi_backtest_v2():
    st.header("Multi-Asset Backtest (Institutional Engine)")
    symbols = list_symbols()
    selected = st.multiselect("Select Symbols", symbols, default=symbols[:2])
    if not selected:
        st.warning("Select at least one symbol.")
        st.stop()
    timeframe = st.selectbox("Timeframe", list(config.data_loader.TIMEFRAME_FOLDERS.keys()), index=0)
    # Dynamic date range per symbol
    st.subheader("Date Range (auto-aligned to common overlap)")
    # Show per-symbol coverage
    coverage_info = {}
    for sym in selected:
        try:
            meta = get_data_metadata(sym, timeframe)
            coverage_info[sym] = f"{meta['start_date'].date()} → {meta['end_date'].date()}"
        except Exception:
            coverage_info[sym] = "Not available"
    st.json(coverage_info)
    # Use first symbol's range as default, then align
    if selected:
        try:
            min_ts, max_ts = get_date_range(selected[0], timeframe)
            start_date = st.date_input("Start date", value=min_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
            end_date = st.date_input("End date", value=max_ts.date(), min_value=min_ts.date(), max_value=max_ts.date())
        except Exception:
            st.error("Could not determine date range from selected symbols")
            st.stop()
    balance = st.number_input("Initial Equity", value=100.0, min_value=1.0, step=1.0)
    same_params = st.checkbox("Use same parameters for all symbols", value=True)
    # Load strategy template
    strategy = default_strategy_template()
    st.subheader("Strategy Parameters")
    params = render_parameter_controls(strategy["parameters"], show_optimize_toggles=False)
    if st.button("RUN BACKTEST"):
        with st.spinner("Running multi-asset backtest..."):
            # Load data with overlap alignment
            data = load_multiple_symbols(selected, timeframe, 
                                       start_date=datetime.combine(start_date, datetime.min.time()),
                                       end_date=datetime.combine(end_date, datetime.max.time()),
                                       require_overlap=True)
            if not data:
                st.error("No overlapping data range for selected symbols")
                st.stop()
            # Run backtest per symbol
            results = {}
            for sym, df in data.items():
                params_to_use = extract_values(params) if same_params else extract_values(strategy["parameters"])
                result = run_backtest(df, params_to_use, initial_equity=balance)
                results[sym] = result
            st.success(f"Backtest completed for {len(results)} symbols")
            # Display results
            for sym, res in results.items():
                st.subheader(f"{sym} - In-Sample")
                st.json(res["in_sample"]["performance"])
                st.subheader(f"{sym} - Out-of-Sample")
                st.json(res["out_of_sample"]["performance"])
        # Export summary
        if st.button("Export Summary"):
            summary = {sym: {"performance": res["performance"]} for sym, res in results.items()}
            export_json(summary, filename="multi_asset_summary.json")


# --------------------------------------------------------------------------------------
# Tab 3: Strategy Optimizer (new engine)
# --------------------------------------------------------------------------------------
def tab_optimizer_v2():
    st.header("Strategy Optimizer (Institutional Engine)")
    symbol = render_symbol_selector()
    if not symbol:
        st.stop()
    timeframe = st.selectbox("Timeframe", list(config.data_loader.TIMEFRAME_FOLDERS.keys()), index=0)
    # Dynamic date range
    date_range = render_date_range_picker(symbol, timeframe)
    if date_range[0] is None:
        st.stop()
    start_date, end_date = date_range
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
        df = load_data_filtered(symbol, timeframe, start_date, end_date)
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
# Tab 4: Data Coverage & Analytics
# --------------------------------------------------------------------------------------
def tab_analytics():
    st.header("Data Coverage & Analytics")
    symbols = list_symbols()
    selected = st.multiselect("Select Symbols", symbols, default=symbols[:5])
    timeframe = st.selectbox("Timeframe", list(config.data_loader.TIMEFRAME_FOLDERS.keys()), index=0)
    if not selected:
        st.stop()
    # Show coverage table
    st.subheader("Data Coverage")
    coverage_data = []
    for sym in selected:
        try:
            meta = get_data_metadata(sym, timeframe)
            coverage_data.append({
                "Symbol": sym,
                "Start": meta.get("start_date", "N/A"),
                "End": meta.get("end_date", "N/A"),
                "Rows": meta.get("rows", 0),
                "Size (MB)": round(meta.get("file_size_mb", 0), 2),
                "Status": "✅ Available" if "error" not in meta else "❌ Error",
            })
        except Exception as e:
            coverage_data.append({
                "Symbol": sym,
                "Start": "N/A",
                "End": "N/A",
                "Rows": 0,
                "Size (MB)": 0,
                "Status": f"❌ {str(e)}",
            })
    st.dataframe(pd.DataFrame(coverage_data))
    # Load and display sample
    if selected:
        sample_sym = selected[0]
        try:
            df = load_data_filtered(sample_sym, timeframe)
            st.subheader(f"Sample Data: {sample_sym} ({len(df)} rows)")
            st.dataframe(df.head(100))
        except Exception as e:
            st.error(f"Failed to load sample data: {e}")


# --------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------
def main():
    st.set_page_config(layout="wide", page_title="Institutional Quant Backtesting & Analytics")
    st.sidebar.title("Navigation")
    tab = st.sidebar.selectbox(
        "Choose Tab",
        ["Single Asset Backtest", "Multi-Asset Backtest", "Strategy Optimizer", "Data Coverage & Analytics"],
    )
    if tab == "Single Asset Backtest":
        tab_single_backtest_v2()
    elif tab == "Multi-Asset Backtest":
        tab_multi_backtest_v2()
    elif tab == "Strategy Optimizer":
        tab_optimizer_v2()
    elif tab == "Data Coverage & Analytics":
        tab_analytics()


if __name__ == "__main__":
    main()
