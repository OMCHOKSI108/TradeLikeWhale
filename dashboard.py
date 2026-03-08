import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import sys
import time
from pathlib import Path

# --- Path Setup ---
PROJECT_ROOT = Path(__file__).resolve().parent

from trading_backend.core.data import load_pair_data
from trading_backend.core.indicators import add_all_indicators
from trading_backend.core.backtest import (
    prepare_backtest_df, run_backtest, run_optimization,
    run_master_optimization, find_best_portfolio_combo,
)

# --- Page Config ---
st.set_page_config(
    page_title="Trading Bot Command Center",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

    html, body, [class*="st-"] { font-family: 'Inter', sans-serif; }
    .main .block-container { padding-top: 1.5rem; }

    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid #0f3460;
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 15px rgba(15, 52, 96, 0.3);
    }
    div[data-testid="stMetric"] label {
        color: #a0aec0 !important; font-size: 0.8rem !important;
        text-transform: uppercase; letter-spacing: 0.05em;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #e2e8f0 !important; font-weight: 700 !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px; background: #0e1117; border-radius: 12px; padding: 4px;
    }
    .stTabs [data-baseweb="tab"] { border-radius: 8px; padding: 10px 24px; font-weight: 600; }
    .stTabs [aria-selected="true"] { background: linear-gradient(135deg, #0f3460, #533483) !important; }

    .section-header {
        background: linear-gradient(90deg, #0f3460, transparent);
        padding: 8px 16px; border-radius: 8px; margin: 12px 0;
        border-left: 4px solid #e94560; color: #e2e8f0;
        font-size: 1.05rem; font-weight: 600;
    }
    .phase-badge {
        display: inline-block; padding: 4px 12px; border-radius: 6px;
        font-weight: 600; font-size: 0.85rem; margin: 4px;
    }
    .phase-active { background: #0f3460; color: #00d2ff; border: 1px solid #00d2ff; }
    .phase-done   { background: #1a3a2a; color: #4caf50; border: 1px solid #4caf50; }
    .phase-wait   { background: #1a1a2e; color: #666; border: 1px solid #333; }
</style>
""", unsafe_allow_html=True)


# --- Plot Helper ---
PLOT_THEME = dict(
    template='plotly_dark',
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    font=dict(family='Inter'),
)

def styled_layout(**kwargs):
    base = dict(PLOT_THEME)
    base.update(kwargs)
    return base


# --- Constants ---
REPORTS_DIR = Path("reports")
SYMBOLS = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
TIMEFRAMES = ["15min", "1hr", "4hr"]

# --- Data Loaders ---
@st.cache_data
def load_final_params():
    path = REPORTS_DIR / "final_model_params.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return {}

@st.cache_data
def load_market_data(symbol, _logger=None):
    return load_pair_data(symbol, _logger)


# --- Header ---
st.markdown("## Trading Bot Command Center")
st.caption("7-Signal Ensemble | Trend + RSI + Stochastic + MACD + BB + Momentum + Volume")

# --- Tabs ---
tab_lb, tab_bt, tab_opt, tab_master, tab_hist = st.tabs([
    "Leaderboard",
    "Run Backtest",
    "Optimize (Single)",
    "Master Optimizer",
    "Trade History",
])


# ═══════════════════════════════════════════════════════════════
# TAB 1: LEADERBOARD
# ═══════════════════════════════════════════════════════════════
with tab_lb:
    st.markdown('<div class="section-header">Best Strategies Ranked by Test Profit</div>', unsafe_allow_html=True)
    final_params = load_final_params()

    if final_params:
        rows = []
        for sym, cfg in final_params.items():
            m = cfg.get("metrics", {})
            p = cfg.get("params", {})
            rows.append({
                "Symbol": sym, "Timeframe": cfg.get("best_timeframe", "?"),
                "Profit ($)": round(m.get("profit", 0), 2),
                "Win Rate (%)": round(m.get("win_rate", 0), 1),
                "EMA Fast": p.get("ema_fast", ""), "EMA Slow": p.get("ema_slow", ""),
                "ADX Thr.": p.get("adx_threshold", ""),
                "SL": round(p.get("sl_atr", 0), 2), "TP": round(p.get("tp_atr", 0), 2),
            })
        df_lb = pd.DataFrame(rows).sort_values("Profit ($)", ascending=False)

        k1, k2, k3, k4 = st.columns(4)
        best = df_lb.iloc[0]
        k1.metric("Top Symbol", best["Symbol"])
        k2.metric("Best Profit", f"${best['Profit ($)']:,.2f}")
        k3.metric("Win Rate", f"{best['Win Rate (%)']:.1f}%")
        k4.metric("Strategies", len(df_lb))

        st.dataframe(
            df_lb.style.background_gradient(subset=["Profit ($)"], cmap="RdYlGn")
                 .format({"Profit ($)": "${:,.2f}", "Win Rate (%)": "{:.1f}%", "SL": "{:.2f}", "TP": "{:.2f}"}),
            width="stretch", hide_index=True,
        )

        fig_bar = px.bar(df_lb, x="Symbol", y="Profit ($)", color="Profit ($)",
                         color_continuous_scale="Tealgrn", text="Profit ($)")
        fig_bar.update_layout(**styled_layout(height=380))
        fig_bar.update_traces(texttemplate='$%{text:,.0f}', textposition='outside')
        st.plotly_chart(fig_bar, width="stretch")

        st.markdown('<div class="section-header">Signal Weight Profiles</div>', unsafe_allow_html=True)
        cols = st.columns(len(final_params))
        for idx, (sym, cfg) in enumerate(final_params.items()):
            p = cfg.get("params", {})
            cats = ["Trend", "RSI", "Stoch", "MACD", "BB"]
            vals = [p.get("w_trend", 0), p.get("w_rsi", 0), p.get("w_stoch", 0), p.get("w_macd", 0), p.get("w_bb", 0)]
            with cols[idx]:
                fig_r = go.Figure(data=go.Scatterpolar(
                    r=vals + [vals[0]], theta=cats + [cats[0]],
                    fill='toself', fillcolor='rgba(233,69,96,0.2)', line=dict(color='#e94560'),
                ))
                fig_r.update_layout(**styled_layout(
                    polar=dict(bgcolor='rgba(0,0,0,0)', radialaxis=dict(visible=True, range=[0, 2])),
                    showlegend=False, title=dict(text=sym, font=dict(size=13)),
                    height=250, margin=dict(l=40, r=40, t=50, b=30),
                ))
                st.plotly_chart(fig_r, width="stretch")
    else:
        st.warning("No `final_model_params.json` found. Run optimization first.")


# ═══════════════════════════════════════════════════════════════
# TAB 2: RUN BACKTEST
# ═══════════════════════════════════════════════════════════════
with tab_bt:
    st.markdown('<div class="section-header">Interactive Backtest Runner</div>', unsafe_allow_html=True)
    col_cfg, col_res = st.columns([1, 3])

    with col_cfg:
        st.subheader("Configuration")
        symbol    = st.selectbox("Symbol", SYMBOLS, key="bt_sym")
        timeframe = st.selectbox("Timeframe", TIMEFRAMES, key="bt_tf")
        n_candles = st.slider("Candles", 1000, 10000, 5000, step=500)
        use_opt   = st.checkbox("Use Optimized Params", value=True)

        fp = load_final_params()
        dp = fp.get(symbol, {}).get("params", {}) if use_opt else {}

        with st.expander("Tune Parameters", expanded=not use_opt):
            ema_fast      = st.number_input("EMA Fast", value=int(dp.get("ema_fast", 50)), min_value=5, max_value=200)
            ema_slow      = st.number_input("EMA Slow", value=int(dp.get("ema_slow", 200)), min_value=50, max_value=500)
            rsi_period    = st.number_input("RSI Period", value=int(dp.get("rsi_period", 14)), min_value=2, max_value=50)
            rsi_upper     = st.number_input("RSI Upper", value=int(dp.get("rsi_upper", 70)), min_value=50, max_value=95)
            rsi_lower     = st.number_input("RSI Lower", value=int(dp.get("rsi_lower", 30)), min_value=5, max_value=50)
            adx_threshold = st.number_input("ADX Threshold", value=int(dp.get("adx_threshold", 25)), min_value=10, max_value=50)
            sl_atr        = st.number_input("SL (ATR)", value=float(dp.get("sl_atr", 1.5)), min_value=0.5, max_value=5.0, step=0.1)
            tp_atr        = st.number_input("TP (ATR)", value=float(dp.get("tp_atr", 2.5)), min_value=0.5, max_value=10.0, step=0.1)

        run_btn = st.button("Run Backtest", type="primary", width="stretch")

    with col_res:
        if run_btn:
            with st.spinner("Running backtest..."):
                params = dict(dp) if use_opt and dp else {}
                params.update({
                    "ema_fast": ema_fast, "ema_slow": ema_slow,
                    "rsi_period": rsi_period, "rsi_upper": rsi_upper, "rsi_lower": rsi_lower,
                    "adx_threshold": adx_threshold, "sl_atr": sl_atr, "tp_atr": tp_atr,
                })
                for k, v in [("stoch_lower", 30), ("stoch_upper", 70), ("macd_fast", 12),
                              ("macd_slow", 26), ("macd_sig", 9), ("bb_period", 20), ("bb_std", 2.0),
                              ("w_trend", 1.0), ("w_rsi", 1.0), ("w_stoch", 1.0), ("w_macd", 1.0),
                              ("w_bb", 1.0), ("w_momentum", 0.0), ("w_volume", 0.0),
                              ("momentum_period", 10), ("momentum_threshold", 0),
                              ("volume_period", 20), ("volume_threshold", 1.2),
                              ("signal_threshold", 0.5), ("use_multitf_filter", False)]:
                    params.setdefault(k, v)

                raw = load_market_data(symbol)
                if timeframe not in raw:
                    st.error(f"No data for {symbol} @ {timeframe}")
                else:
                    df = raw[timeframe].copy()
                    if len(df) > n_candles:
                        df = df.iloc[-n_candles:].reset_index(drop=True)
                    df = add_all_indicators(df, config=params)
                    df = prepare_backtest_df(df, params)
                    stats, eq, trades = run_backtest(df, params)

                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Net Profit", f"${stats['profit']:,.2f}")
                    m2.metric("Win Rate", f"{stats['win_rate']:.1f}%")
                    m3.metric("Total Trades", stats["total_trades"])
                    m4.metric("Max Drawdown", f"{stats['max_drawdown']:.1f}%")

                    # Equity Curve (time-indexed)
                    st.markdown('<div class="section-header">Equity Curve</div>', unsafe_allow_html=True)
                    df_eq = pd.DataFrame(eq)
                    x_col = 'time' if 'time' in df_eq.columns and df_eq['time'].iloc[0] != 0 else 'step'
                    fig_eq = go.Figure()
                    fig_eq.add_trace(go.Scatter(x=df_eq[x_col], y=df_eq["equity"],
                        fill='tozeroy', fillcolor='rgba(15,52,96,0.3)',
                        line=dict(color='#00d2ff', width=2), name='Equity'))
                    fig_eq.add_hline(y=10000, line_dash="dash", line_color="#e94560",
                                    annotation_text="Initial Capital")
                    fig_eq.update_layout(**styled_layout(height=400,
                        xaxis_title="Time" if x_col == 'time' else "Candle",
                        yaxis_title="Equity ($)", margin=dict(l=60, r=20, t=20, b=40)))
                    st.plotly_chart(fig_eq, width="stretch")

                    w_col, l_col = st.columns(2)
                    with w_col:
                        st.markdown('<div class="section-header">Win / Loss</div>', unsafe_allow_html=True)
                        fig_wl = go.Figure(data=[go.Pie(labels=["Wins", "Losses"],
                            values=[stats["wins"], stats["losses"]], hole=0.5,
                            marker_colors=["#00d2ff", "#e94560"])])
                        fig_wl.update_layout(**styled_layout(height=280, showlegend=True,
                            margin=dict(l=20, r=20, t=30, b=20)))
                        st.plotly_chart(fig_wl, width="stretch")

                    with l_col:
                        st.markdown('<div class="section-header">PnL Distribution</div>', unsafe_allow_html=True)
                        exits = [t for t in trades if t["pnl"] != 0]
                        if exits:
                            fig_h = px.histogram(pd.DataFrame(exits), x="pnl", nbins=30,
                                color_discrete_sequence=["#533483"])
                            fig_h.update_layout(**styled_layout(height=280, xaxis_title="PnL ($)",
                                margin=dict(l=20, r=20, t=30, b=20)))
                            st.plotly_chart(fig_h, width="stretch")

                    st.markdown('<div class="section-header">Trade Log (Last 20)</div>', unsafe_allow_html=True)
                    if trades:
                        df_t = pd.DataFrame(trades)
                        st.dataframe(df_t.tail(20), width="stretch", hide_index=True)
                        st.download_button("Download Trade Log (CSV)",
                            df_t.to_csv(index=False).encode("utf-8"),
                            f"backtest_{symbol}_{timeframe}.csv", "text/csv")
        else:
            st.info("Configure your backtest on the left and click **Run Backtest**.")


# ═══════════════════════════════════════════════════════════════
# TAB 3: OPTIMIZE (SINGLE)
# ═══════════════════════════════════════════════════════════════
with tab_opt:
    st.markdown('<div class="section-header">Optimize a Single Symbol</div>', unsafe_allow_html=True)

    ol, orr = st.columns([1, 3])
    with ol:
        st.subheader("Setup")
        opt_sym = st.selectbox("Symbol", SYMBOLS, key="opt_sym")
        opt_tf  = st.selectbox("Timeframe", TIMEFRAMES, key="opt_tf")
        opt_n   = st.slider("Candles", 1000, 10000, 5000, step=500, key="opt_n")
        opt_t   = st.slider("Trials", 20, 200, 50, step=10, key="opt_t")
        st.caption("28+ params searched: EMAs, RSI, Stoch, MACD, BB, Momentum, Volume, Weights, Risk")
        opt_go  = st.button("Start Optimization", type="primary", width="stretch")

    with orr:
        if opt_go:
            pb = st.progress(0, text="Loading data...")
            raw = load_market_data(opt_sym)
            if opt_tf not in raw:
                st.error(f"No data for {opt_sym} @ {opt_tf}")
            else:
                df = raw[opt_tf].copy()
                if len(df) > opt_n:
                    df = df.iloc[-opt_n:].reset_index(drop=True)
                df = add_all_indicators(df)
                pb.progress(5, text="Running Optuna (28+ parameters)...")

                def _pcb(cur, tot, bv, bp):
                    pb.progress(min(int((cur/tot)*95)+5, 100),
                                text=f"Trial {cur}/{tot} | Best Score: {bv:,.0f}")

                bp, hist, study = run_optimization(df, n_trials=opt_t, callback=_pcb)
                pb.progress(100, text="Optimization Complete!")

                df_f = prepare_backtest_df(df, bp)
                fs, feq, ftl = run_backtest(df_f, bp)

                r1, r2, r3, r4 = st.columns(4)
                r1.metric("Best Profit", f"${fs['profit']:,.2f}")
                r2.metric("Win Rate", f"{fs['win_rate']:.1f}%")
                r3.metric("Trades", fs['total_trades'])
                r4.metric("Max DD", f"{fs['max_drawdown']:.1f}%")

                # Score convergence
                st.markdown('<div class="section-header">Score Convergence</div>', unsafe_allow_html=True)
                dfh = pd.DataFrame(hist)
                dfh['best_score'] = dfh['score'].cummax()
                fig_c = go.Figure()
                fig_c.add_trace(go.Scatter(x=dfh['trial'], y=dfh['score'], mode='markers',
                    name='Trial', marker=dict(color='#533483', size=6, opacity=0.6)))
                fig_c.add_trace(go.Scatter(x=dfh['trial'], y=dfh['best_score'], mode='lines',
                    name='Best', line=dict(color='#00d2ff', width=3)))
                fig_c.update_layout(**styled_layout(height=350, xaxis_title='Trial #',
                    yaxis_title='Score', margin=dict(l=60, r=20, t=20, b=40)))
                st.plotly_chart(fig_c, width="stretch")

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown('<div class="section-header">Profit vs Win Rate</div>', unsafe_allow_html=True)
                    valid = dfh[dfh['score'] > -999]
                    fig_s = px.scatter(valid, x='win_rate', y='profit', color='score', size='trades',
                        color_continuous_scale='Tealgrn', hover_data=['trial', 'ema_fast', 'ema_slow'])
                    fig_s.update_layout(**styled_layout(height=350, xaxis_title='Win Rate (%)', yaxis_title='Profit ($)'))
                    st.plotly_chart(fig_s, width="stretch")
                with c2:
                    st.markdown('<div class="section-header">Best Weight Profile</div>', unsafe_allow_html=True)
                    cats7 = ['Trend', 'RSI', 'Stoch', 'MACD', 'BB', 'Mom', 'Vol']
                    v7 = [bp.get('w_trend', 0), bp.get('w_rsi', 0), bp.get('w_stoch', 0),
                          bp.get('w_macd', 0), bp.get('w_bb', 0), bp.get('w_momentum', 0), bp.get('w_volume', 0)]
                    fig_rr = go.Figure(data=go.Scatterpolar(r=v7+[v7[0]], theta=cats7+[cats7[0]],
                        fill='toself', fillcolor='rgba(0,210,255,0.2)', line=dict(color='#00d2ff', width=2)))
                    fig_rr.update_layout(**styled_layout(
                        polar=dict(bgcolor='rgba(0,0,0,0)', radialaxis=dict(visible=True, range=[0, 2.6])),
                        height=350, margin=dict(l=60, r=60, t=30, b=30)))
                    st.plotly_chart(fig_rr, width="stretch")

                # Equity Curve
                st.markdown('<div class="section-header">Equity Curve (Best)</div>', unsafe_allow_html=True)
                dfe = pd.DataFrame(feq)
                x_c = 'time' if 'time' in dfe.columns and dfe['time'].iloc[0] != 0 else 'step'
                fig_e = go.Figure()
                fig_e.add_trace(go.Scatter(x=dfe[x_c], y=dfe['equity'], fill='tozeroy',
                    fillcolor='rgba(15,52,96,0.3)', line=dict(color='#00d2ff', width=2)))
                fig_e.add_hline(y=10000, line_dash='dash', line_color='#e94560', annotation_text='Initial')
                fig_e.update_layout(**styled_layout(height=350, xaxis_title='Time' if x_c == 'time' else 'Candle',
                    yaxis_title='Equity ($)', margin=dict(l=60, r=20, t=20, b=40)))
                st.plotly_chart(fig_e, width="stretch")

                # Trial table
                st.markdown('<div class="section-header">All Trials</div>', unsafe_allow_html=True)
                disp = ['trial', 'score', 'profit', 'win_rate', 'trades', 'max_drawdown',
                        'ema_fast', 'ema_slow', 'w_trend', 'w_rsi', 'w_stoch', 'w_macd',
                        'w_bb', 'w_momentum', 'w_volume', 'sl_atr', 'tp_atr']
                avail = [c for c in disp if c in dfh.columns]
                st.dataframe(dfh[avail].sort_values('score', ascending=False), width="stretch", hide_index=True)

                st.json(bp)

                s1, s2 = st.columns(2)
                with s1:
                    st.download_button("Download Best Params (JSON)",
                        json.dumps(bp, indent=2).encode('utf-8'),
                        f"best_{opt_sym}_{opt_tf}.json", "application/json")
                with s2:
                    st.download_button("Download Trials (CSV)",
                        dfh.to_csv(index=False).encode('utf-8'),
                        f"trials_{opt_sym}_{opt_tf}.csv", "text/csv")
        else:
            st.info("Select symbol, timeframe, trials, then click **Start Optimization**.")
            st.markdown("""
            **Searches 28+ parameters:**
            EMA Fast/Slow, RSI Period/Upper/Lower, Stochastic bounds,
            MACD Fast/Slow/Signal, BB Period/StdDev, ADX threshold,
            Momentum Period/Threshold, Volume Period/Threshold,
            Signal Threshold, 7 Signal Weights, SL/TP ATR multipliers, Multi-TF filter
            """)


# ═══════════════════════════════════════════════════════════════
# TAB 4: MASTER OPTIMIZER
# ═══════════════════════════════════════════════════════════════
with tab_master:
    st.markdown('<div class="section-header">Master Optimizer: All Symbols → Best Portfolio</div>',
                unsafe_allow_html=True)

    # --- Load Last Run Results ---
    report_path = REPORTS_DIR / "master_backtest_report.json"
    params_path = REPORTS_DIR / "final_model_params.json"
    
    if report_path.exists() and params_path.exists():
        try:
            with open(report_path) as f:
                last_report = json.load(f)
            with open(params_path) as f:
                last_params = json.load(f)
                
            st.success(f"Loaded results from last run: {last_report.get('generated_at', 'Unknown Date')}")
            
            # Best Portfolio Section
            if 'portfolio_analysis' in last_report and last_report['portfolio_analysis']:
                pa = last_report['portfolio_analysis']
                bc = pa.get('best_combination', {})
                if bc:
                    st.markdown("### 🏆 Best Portfolio Combination")
                    b1, b2, b3 = st.columns(3)
                    b1.metric("Symbols", " + ".join(bc.get("symbols", [])))
                    b2.metric("Combined Profit", f"${bc.get('combined_profit', 0):,.2f}")
                    b3.metric("Win Rate", f"{bc.get('win_rate', 0):.1f}%")
            
            # Leaderboard Section
            if 'leaderboard' in last_report:
                st.markdown("### 🥇 Top Performing Strategies")
                lb = pd.DataFrame(last_report['leaderboard'])
                st.dataframe(
                    lb.head(10).style.background_gradient(subset=['profit'], cmap='RdYlGn')
                      .format({'profit': '${:,.2f}', 'win_rate': '{:.1f}%'}),
                    width="stretch", hide_index=True
                )
                
            # JSON Display Section
            st.markdown("### 📝 Final Strategy JSON (Best Params)")
            st.json(last_params, expanded=False)
            
            d_col1, d_col2 = st.columns(2)
            with d_col1:
                st.download_button(
                    label="Download Final Strategy JSON",
                    data=json.dumps(last_params, indent=4),
                    file_name="final_strategy_params.json",
                    mime="application/json"
                )
            with d_col2:
                 st.download_button(
                    label="Download Full Report JSON",
                    data=json.dumps(last_report, indent=4),
                    file_name="master_backtest_report.json",
                    mime="application/json"
                )
                
            st.markdown("---")
            st.markdown("#### Run New Optimization")
            
        except Exception as e:
            st.error(f"Error loading previous results: {e}")

    st.markdown("""
    **3 Phases:**
    1. **Optimize** each symbol × timeframe individually (find best params per symbol)
    2. **Rank** all symbols by profit and win rate
    3. **Portfolio** test all 2^N combinations to find the best subset of symbols to trade together
    """)

    mo_left, mo_right = st.columns([1, 3])

    with mo_left:
        st.subheader("Configuration")
        mo_symbols = st.multiselect("Symbols", SYMBOLS, default=SYMBOLS, key="mo_sym")
        mo_tfs     = st.multiselect("Timeframes", TIMEFRAMES, default=TIMEFRAMES, key="mo_tf")
        mo_trials  = st.slider("Trials per Combo", 20, 150, 40, step=10, key="mo_trials")
        mo_candles = st.slider("Candles", 1000, 10000, 5000, step=500, key="mo_candles")

        total = len(mo_symbols) * len(mo_tfs) * mo_trials
        st.caption(f"Total trials: **{total:,}** ({len(mo_symbols)} symbols × {len(mo_tfs)} TFs × {mo_trials} trials)")

        mo_go = st.button("Launch Master Optimization", type="primary", width="stretch")

    with mo_right:
        if mo_go:
            if not mo_symbols or not mo_tfs:
                st.error("Select at least one symbol and one timeframe.")
            else:
                # Phase badges
                phase_html = st.empty()
                progress = st.progress(0, text="Initializing...")
                status = st.empty()
                live_table = st.empty()

                # Track live results
                live_results = {}

                def _master_cb(phase, sym, tf, trial_num, total_t, best_val, combo_idx, total_combos):
                    # Update progress bar
                    overall_pct = int((combo_idx - 1) / total_combos * 100) + int(trial_num / total_t * (100 / total_combos))
                    overall_pct = min(overall_pct, 99)
                    progress.progress(overall_pct,
                        text=f"Phase 1: {sym} @ {tf} | Trial {trial_num}/{total_t} | Best: {best_val:,.0f}")

                    # Update phase badges
                    phase_html.markdown(
                        f'<span class="phase-badge phase-active">PHASE 1: OPTIMIZING</span> '
                        f'<span class="phase-badge phase-wait">PHASE 2: RANKING</span> '
                        f'<span class="phase-badge phase-wait">PHASE 3: PORTFOLIO</span>',
                        unsafe_allow_html=True
                    )

                # Phase 1: Run master optimization
                start_time = time.time()
                master_results = run_master_optimization(
                    load_data_fn=load_market_data,
                    add_indicators_fn=add_all_indicators,
                    symbols=mo_symbols,
                    timeframes=mo_tfs,
                    n_trials=mo_trials,
                    n_candles=mo_candles,
                    progress_callback=_master_cb,
                )
                elapsed = time.time() - start_time

                # Phase 2: Ranking
                phase_html.markdown(
                    f'<span class="phase-badge phase-done">PHASE 1: DONE ({elapsed:.0f}s)</span> '
                    f'<span class="phase-badge phase-active">PHASE 2: RANKING</span> '
                    f'<span class="phase-badge phase-wait">PHASE 3: PORTFOLIO</span>',
                    unsafe_allow_html=True
                )
                progress.progress(85, text="Phase 2: Ranking results...")

                # Display per-symbol results
                st.markdown('<div class="section-header">Phase 1 Results: Best Strategy per Symbol</div>',
                            unsafe_allow_html=True)

                sym_rows = []
                for sym, res in master_results.items():
                    s = res['stats']
                    p = res['params']
                    sym_rows.append({
                        'Symbol': sym, 'Timeframe': res['best_timeframe'],
                        'Profit ($)': s['profit'], 'Win Rate (%)': s['win_rate'],
                        'Trades': s['total_trades'], 'Max DD (%)': s['max_drawdown'],
                        'EMA Fast': p.get('ema_fast', ''), 'EMA Slow': p.get('ema_slow', ''),
                        'Sig Thresh': round(p.get('signal_threshold', 0.5), 2),
                    })
                df_sym = pd.DataFrame(sym_rows).sort_values('Profit ($)', ascending=False)

                # KPI Row
                total_profit = df_sym['Profit ($)'].sum()
                avg_wr = df_sym['Win Rate (%)'].mean()
                kk1, kk2, kk3, kk4 = st.columns(4)
                kk1.metric("Symbols Optimized", len(df_sym))
                kk2.metric("Total Profit", f"${total_profit:,.2f}")
                kk3.metric("Avg Win Rate", f"{avg_wr:.1f}%")
                kk4.metric("Time Elapsed", f"{elapsed:.0f}s")

                st.dataframe(
                    df_sym.style.background_gradient(subset=['Profit ($)'], cmap='RdYlGn')
                         .format({'Profit ($)': '${:,.2f}', 'Win Rate (%)': '{:.1f}%',
                                  'Max DD (%)': '{:.1f}%', 'Sig Thresh': '{:.2f}'}),
                    width="stretch", hide_index=True,
                )

                # Per-symbol equity curves
                st.markdown('<div class="section-header">Equity Curves (Time → Equity)</div>',
                            unsafe_allow_html=True)
                fig_all_eq = go.Figure()
                colors = ['#00d2ff', '#e94560', '#4caf50', '#ff9800', '#9c27b0']
                for idx, (sym, res) in enumerate(master_results.items()):
                    dfeq = pd.DataFrame(res['equity'])
                    x_c = 'time' if 'time' in dfeq.columns and dfeq['time'].iloc[0] != 0 else 'step'
                    fig_all_eq.add_trace(go.Scatter(
                        x=dfeq[x_c], y=dfeq['equity'],
                        name=f"{sym} ({res['best_timeframe']})",
                        line=dict(color=colors[idx % len(colors)], width=2),
                    ))
                fig_all_eq.add_hline(y=10000, line_dash='dash', line_color='#666',
                                    annotation_text='Initial Capital')
                fig_all_eq.update_layout(**styled_layout(
                    height=450, xaxis_title='Time', yaxis_title='Equity ($)',
                    margin=dict(l=60, r=20, t=30, b=40),
                ))
                st.plotly_chart(fig_all_eq, width="stretch")

                # Per-symbol profit over time
                st.markdown('<div class="section-header">Profit Curves (Time → Net Profit)</div>',
                            unsafe_allow_html=True)
                fig_profit = go.Figure()
                for idx, (sym, res) in enumerate(master_results.items()):
                    dfeq = pd.DataFrame(res['equity'])
                    dfeq['profit'] = dfeq['equity'] - 10000
                    x_c = 'time' if 'time' in dfeq.columns and dfeq['time'].iloc[0] != 0 else 'step'
                    fig_profit.add_trace(go.Scatter(
                        x=dfeq[x_c], y=dfeq['profit'],
                        name=f"{sym}",
                        line=dict(color=colors[idx % len(colors)], width=2),
                    ))
                fig_profit.add_hline(y=0, line_dash='dash', line_color='#666')
                fig_profit.update_layout(**styled_layout(
                    height=400, xaxis_title='Time', yaxis_title='Net Profit ($)',
                    margin=dict(l=60, r=20, t=30, b=40),
                ))
                st.plotly_chart(fig_profit, width="stretch")

                # Phase 3: Portfolio Combinations
                phase_html.markdown(
                    f'<span class="phase-badge phase-done">PHASE 1: DONE</span> '
                    f'<span class="phase-badge phase-done">PHASE 2: DONE</span> '
                    f'<span class="phase-badge phase-active">PHASE 3: PORTFOLIO COMBOS</span>',
                    unsafe_allow_html=True
                )
                progress.progress(90, text="Phase 3: Testing portfolio combinations...")

                ranked_combos = find_best_portfolio_combo(master_results)

                progress.progress(100, text="All Phases Complete!")
                phase_html.markdown(
                    f'<span class="phase-badge phase-done">PHASE 1: DONE</span> '
                    f'<span class="phase-badge phase-done">PHASE 2: DONE</span> '
                    f'<span class="phase-badge phase-done">PHASE 3: DONE</span>',
                    unsafe_allow_html=True
                )

                st.markdown('<div class="section-header">Phase 3: Best Portfolio Combinations</div>',
                            unsafe_allow_html=True)

                combo_rows = []
                for c in ranked_combos[:20]:  # top 20
                    combo_rows.append({
                        'Symbols': ' + '.join(c['symbols']),
                        'N': c['n_symbols'],
                        'Combined Profit ($)': c['combined_profit'],
                        'Win Rate (%)': c['combined_win_rate'],
                        'Avg DD (%)': c['avg_drawdown'],
                        'Total Trades': c['total_trades'],
                    })
                df_combos = pd.DataFrame(combo_rows)

                # Highlight the best combo
                best_combo = ranked_combos[0]
                bc1, bc2, bc3, bc4 = st.columns(4)
                bc1.metric("Best Combo", ' + '.join(best_combo['symbols']))
                bc2.metric("Combined Profit", f"${best_combo['combined_profit']:,.2f}")
                bc3.metric("Win Rate", f"{best_combo['combined_win_rate']:.1f}%")
                bc4.metric("Symbols", best_combo['n_symbols'])

                st.dataframe(
                    df_combos.style.background_gradient(subset=['Combined Profit ($)'], cmap='RdYlGn')
                        .format({'Combined Profit ($)': '${:,.2f}', 'Win Rate (%)': '{:.1f}%',
                                 'Avg DD (%)': '{:.1f}%'}),
                    width="stretch", hide_index=True,
                )

                # Portfolio combo bar chart
                fig_combo = px.bar(
                    df_combos.head(10), x='Symbols', y='Combined Profit ($)',
                    color='Combined Profit ($)', color_continuous_scale='Tealgrn',
                    text='Combined Profit ($)',
                )
                fig_combo.update_layout(**styled_layout(height=400))
                fig_combo.update_traces(texttemplate='$%{text:,.0f}', textposition='outside')
                fig_combo.update_xaxes(tickangle=45)
                st.plotly_chart(fig_combo, width="stretch")

                # Weight radar for each symbol in best combo
                st.markdown('<div class="section-header">Signal Weights (Best Combo Symbols)</div>',
                            unsafe_allow_html=True)
                best_syms = best_combo['symbols']
                w_cols = st.columns(len(best_syms))
                for idx, sym in enumerate(best_syms):
                    p = master_results[sym]['params']
                    cats7 = ['Trend', 'RSI', 'Stoch', 'MACD', 'BB', 'Mom', 'Vol']
                    v7 = [p.get('w_trend', 0), p.get('w_rsi', 0), p.get('w_stoch', 0),
                          p.get('w_macd', 0), p.get('w_bb', 0),
                          p.get('w_momentum', 0), p.get('w_volume', 0)]
                    with w_cols[idx]:
                        fig_wr = go.Figure(data=go.Scatterpolar(
                            r=v7+[v7[0]], theta=cats7+[cats7[0]],
                            fill='toself', fillcolor='rgba(0,210,255,0.15)',
                            line=dict(color=colors[idx % len(colors)], width=2),
                        ))
                        fig_wr.update_layout(**styled_layout(
                            polar=dict(bgcolor='rgba(0,0,0,0)',
                                       radialaxis=dict(visible=True, range=[0, 2.6])),
                            title=dict(text=sym, font=dict(size=13)),
                            height=280, margin=dict(l=40, r=40, t=50, b=30), showlegend=False,
                        ))
                        st.plotly_chart(fig_wr, width="stretch")

                # Download all results
                st.markdown('<div class="section-header">Export Results</div>', unsafe_allow_html=True)
                d1, d2, d3 = st.columns(3)
                with d1:
                    # Master params JSON
                    export = {}
                    for sym, res in master_results.items():
                        export[sym] = {
                            'best_timeframe': res['best_timeframe'],
                            'params': res['params'],
                            'metrics': res['stats'],
                        }
                    st.download_button("Download Master Params (JSON)",
                        json.dumps(export, indent=2).encode('utf-8'),
                        "master_optimized_params.json", "application/json")
                with d2:
                    st.download_button("Download Rankings (CSV)",
                        df_sym.to_csv(index=False).encode('utf-8'),
                        "symbol_rankings.csv", "text/csv")
                with d3:
                    st.download_button("Download Combos (CSV)",
                        df_combos.to_csv(index=False).encode('utf-8'),
                        "portfolio_combos.csv", "text/csv")

        else:
            st.info("Select symbols, timeframes, and trial count, then click **Launch Master Optimization**.")
            st.markdown("""
            **What happens:**
            1. Each symbol is optimized across all selected timeframes (28+ params)
            2. The best timeframe per symbol is automatically selected
            3. All 2^N combinations are tested to find the optimal portfolio
            4. Time-indexed equity & profit curves are generated for each symbol
            5. Export everything as JSON/CSV
            """)


# ═══════════════════════════════════════════════════════════════
# TAB 5: TRADE HISTORY
# ═══════════════════════════════════════════════════════════════
with tab_hist:
    st.markdown('<div class="section-header">Portfolio Backtest History</div>', unsafe_allow_html=True)
    eq_path = REPORTS_DIR / "portfolio_equity.csv"
    trades_path = REPORTS_DIR / "portfolio_trades.csv"

    if eq_path.exists():
        df_eq_hist = pd.read_csv(eq_path)
        fig_eh = go.Figure()
        fig_eh.add_trace(go.Scatter(x=df_eq_hist["step"], y=df_eq_hist["equity"],
            fill='tozeroy', fillcolor='rgba(83,52,131,0.25)', line=dict(color='#533483', width=2)))
        fig_eh.update_layout(**styled_layout(height=350, xaxis_title="Step", yaxis_title="Equity ($)"))
        st.plotly_chart(fig_eh, width="stretch")
    else:
        st.info("No portfolio equity data yet.")

    if trades_path.exists():
        df_th = pd.read_csv(trades_path)
        t1, t2, t3 = st.columns(3)
        t1.metric("Total Trades", len(df_th))
        if "pnl" in df_th.columns:
            t2.metric("Total PnL", f"${df_th['pnl'].sum():,.2f}")
        if "pair" in df_th.columns:
            t3.metric("Pairs Traded", df_th["pair"].nunique())
        st.dataframe(df_th.tail(30), width="stretch", hide_index=True)
        st.download_button("Download History (CSV)", df_th.to_csv(index=False).encode("utf-8"),
                           "portfolio_trades.csv", "text/csv")
    else:
        st.info("No trade history yet.")
