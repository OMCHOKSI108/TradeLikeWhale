import os
import re
import sys
import time
import logging
import argparse
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

import MetaTrader5 as mt5
import pandas as pd
from dotenv import load_dotenv


# --------------------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------------------

TIMEFRAMES: Dict[str, int] = {
    "1min": mt5.TIMEFRAME_M1,
    "5min": mt5.TIMEFRAME_M5,
    "15min": mt5.TIMEFRAME_M15,
    "30min": mt5.TIMEFRAME_M30,
    "1hr": mt5.TIMEFRAME_H1,
    "4hr": mt5.TIMEFRAME_H4,
    "1day": mt5.TIMEFRAME_D1,
}

TIMEFRAME_FOLDERS: Dict[str, str] = {
    "1min": "1min_time",
    "5min": "5min_time",
    "15min": "15min_time",
    "30min": "30min_time",
    "1hr": "1hr_time",
    "4hr": "4hr_time",
    "1day": "1day_time",
}

OUTPUT_BASE_DIRNAME = "ALL_TIME_DATA"
CHUNK_BARS = 100_000
RATE_LIMIT_SLEEP_SECONDS = 0.15


FOREX_SYMBOLS = [
    "AUDUSD#",
    "EURUSD#",
    "GBPUSD#",
    "NZDUSD#",
    "USDCAD#",
    "USDCHF#",
    "USDJPY#",
    "AUDCAD#",
    "AUDCHF#",
    "AUDJPY#",
    "AUDNZD#",
    "CADCHF#",
    "CADJPY#",
    "CHFJPY#",
    "EURAUD#",
    "EURCAD#",
    "EURCHF#",
    "EURGBP#",
    "EURJPY#",
    "EURNZD#",
    "GBPAUD#",
    "GBPCAD#",
    "GBPCHF#",
    "GBPJPY#",
    "GBPNZD#",
    "NZDCAD#",
    "NZDCHF#",
    "NZDJPY#",
]

CRYPTO_SYMBOLS = [
    "1INCHUSD#",
    "AAVEUSD#",
    "ADAUSD#",
    "ALGOUSD#",
    "APEUSD#",
    "APTUSD#",
    "ARBUSD#",
    "ATOMUSD#",
    "AVAXUSD#",
    "AXSUSD#",
    "BATUSD#",
    "BCHUSD#",
    "BTCEUR#",
    "BTCGBP#",
    "BTCUSD#",
    "BTGJPY#",
    "BTGUSD#",
    "CHZUSD#",
    "COMPUSD#",
    "CRVUSD#",
    "DASHUSD#",
    "DOGEUSD#",
    "DOTUSD#",
    "EGLDUSD#",
    "ENJUSD#",
    "ETCUSD#",
    "ETHBTC#",
    "ETHEUR#",
    "ETHGBP#",
    "ETHUSD#",
    "FILUSD#",
    "FLOWUSD#",
    "GRTUSD#",
    "ICPUSD#",
    "IMXUSD#",
    "LDOUSD#",
    "LINKUSD#",
    "LRCUSD#",
    "LTCUSD#",
    "MANAUSD#",
    "MATICUSD#",
    "NEARUSD#",
    "OPUSD#",
    "SANDUSD#",
    "SHIBUSD#",
    "SNXUSD#",
    "SOLUSD#",
    "STORJUSD#",
    "STXUSD#",
    "SUSHIUSD#",
    "UMAUSD#",
    "UNIUSD#",
    "XLMUSD#",
    "XRPUSD#",
    "XTZUSD#",
    "ZECUSD#",
    "ZRXUSD#",
    "BTCJPY#",
    "VAULTAUSD#",
]

STOCK_SYMBOLS = [
    "Nvidia",
    "Tesla",
    "Amazon",
    "Intel",
    "Ford",
    "Rivian",
    "Plug Power",
    "Pinterest",
    "DraftKings",
    "BancoBradesco",
    "Nu Holdings",
    "Gerdau",
    "MARA Holdings",
    "Transocean",
]

METAL_SYMBOLS = [
    "GOLD.i#",
    "SILVER.i#",
    "XAUEUR.i#",
    "XPDUSD.i#",
    "XPTUSD.i#",
    "GAUCNH.i#",
    "XAUCNH.i#",
    "XAUJPY.i#",
    "GAUUSD.i#",
]


# --------------------------------------------------------------------------------------
# Utilities
# --------------------------------------------------------------------------------------


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def normalize_symbol_name(name: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", name.upper())


def _sanitize_mt5_path(path: str) -> str:
    # MT5 IPC startup can fail if a Windows path with backslashes is interpreted with escapes
    # (e.g., "\t" becomes a tab). Using forward slashes is the safest.
    return path.strip().strip('"').strip("'").replace("\\", "/")


@dataclass(frozen=True)
class ResolvedSymbol:
    requested: str
    resolved: str


def connect_mt5(cli_login: Optional[int] = None, cli_password: Optional[str] = None, cli_server: Optional[str] = None,
                cli_path: Optional[str] = None) -> bool:
    load_dotenv()

    login_env = os.getenv("MT5_LOGIN")
    password_env = os.getenv("MT5_PASSWORD")
    server_env = os.getenv("MT5_SERVER")
    path_env = os.getenv("MT5_PATH")

    login = cli_login if cli_login is not None else (int(login_env) if login_env else None)
    password = cli_password if cli_password is not None else password_env
    server = cli_server if cli_server is not None else server_env

    candidate_paths: List[Optional[str]] = [cli_path, path_env, None]
    candidate_paths.extend(
        [
            r"C:/Program Files/MetaTrader 5/terminal64.exe",
            r"C:/Program Files/MetaTrader 5/terminal.exe",
            r"C:/Program Files (x86)/MetaTrader 5/terminal64.exe",
            r"C:/Program Files (x86)/MetaTrader 5/terminal.exe",
        ]
    )

    tried: List[Dict[str, object]] = []

    ok = False

    for path in candidate_paths:
        init_kwargs: Dict[str, object] = {}

        if path:
            sanitized = _sanitize_mt5_path(path)
            if os.path.exists(sanitized.replace("/", "\\")) or os.path.exists(sanitized):
                init_kwargs["path"] = sanitized

        if login is not None and password and server:
            init_kwargs["login"] = login
            init_kwargs["password"] = password
            init_kwargs["server"] = server

        tried.append(init_kwargs)
        ok = mt5.initialize(**init_kwargs)
        if ok:
            break

    if not ok:
        logging.error("MT5 initialize failed: %s", mt5.last_error())
        logging.error("Tried initialize kwargs: %s", tried)
        logging.error(
            "Fix: ensure MetaTrader 5 terminal is installed and can be started, or pass --path 'C:/.../terminal64.exe'."
        )
        return False

    account = mt5.account_info()
    if account is None:
        logging.error("MT5 account_info() returned None: %s", mt5.last_error())
        return False

    logging.info(
        "Connected to MT5 | login=%s | balance=%s | server=%s",
        account.login,
        account.balance,
        server or "<default>",
    )
    return True


def get_symbol_universe() -> List[str]:
    symbols = mt5.symbols_get()
    if not symbols:
        return []
    return [s.name for s in symbols]


def resolve_symbol(requested: str, universe: List[str]) -> Optional[ResolvedSymbol]:
    if requested in universe:
        return ResolvedSymbol(requested=requested, resolved=requested)

    req_norm = normalize_symbol_name(requested)

    exact_norm_matches = [s for s in universe if normalize_symbol_name(s) == req_norm]
    if exact_norm_matches:
        preferred = None
        for cand in exact_norm_matches:
            if cand == requested:
                preferred = cand
                break
        if preferred is None:
            for cand in exact_norm_matches:
                if cand.endswith("#"):
                    preferred = cand
                    break
        if preferred is None:
            preferred = exact_norm_matches[0]
        return ResolvedSymbol(requested=requested, resolved=preferred)

    # Try common suffix/prefix variations
    variations = [
        requested.rstrip("#"),
        requested.rstrip("#") + "#",
        requested.replace(" ", ""),
        requested.replace(" ", "") + "#",
    ]

    seen = set()
    for v in variations:
        if not v or v in seen:
            continue
        seen.add(v)
        if v in universe:
            return ResolvedSymbol(requested=requested, resolved=v)

        v_norm = normalize_symbol_name(v)
        for cand in universe:
            if normalize_symbol_name(cand) == v_norm:
                return ResolvedSymbol(requested=requested, resolved=cand)

    # Fuzzy fallback: startswith / contains
    req_upper = requested.upper().replace(" ", "")
    candidates = []
    for cand in universe:
        cand_upper = cand.upper().replace(" ", "")
        if cand_upper == req_upper:
            candidates.append(cand)
        elif cand_upper.startswith(req_upper):
            candidates.append(cand)
        elif req_upper and req_upper in cand_upper:
            candidates.append(cand)

    if candidates:
        # Prefer same normalized match if any
        best = candidates[0]
        best_score = -1
        for cand in candidates:
            score = 0
            if normalize_symbol_name(cand) == req_norm:
                score += 10
            if cand.endswith("#"):
                score += 1
            if cand.upper().replace(" ", "") == req_upper:
                score += 5
            if score > best_score:
                best = cand
                best_score = score
        return ResolvedSymbol(requested=requested, resolved=best)

    return None


def ensure_symbol_selected(symbol: str) -> bool:
    info = mt5.symbol_info(symbol)
    if info is None:
        return False

    if not info.visible:
        if not mt5.symbol_select(symbol, True):
            return False

    tick = mt5.symbol_info_tick(symbol)
    return tick is not None


def fetch_all_rates(symbol: str, timeframe: int, chunk_bars: int = CHUNK_BARS) -> pd.DataFrame:
    all_chunks: List[pd.DataFrame] = []
    pos = 0
    effective_chunk = chunk_bars

    while True:
        requested_count = effective_chunk
        rates = mt5.copy_rates_from_pos(symbol, timeframe, pos, requested_count)

        if rates is None:
            err = mt5.last_error()

            # Some symbols/timeframes return "Invalid params" even though the call is syntactically correct.
            # Retry with smaller requests; if still failing, skip gracefully.
            if requested_count > 10_000:
                smaller = 10_000
                logging.warning(
                    "copy_rates_from_pos failed for %s tf=%s pos=%s count=%s (%s). Retrying with count=%s",
                    symbol,
                    timeframe,
                    pos,
                    requested_count,
                    err,
                    smaller,
                )
                requested_count = smaller
                effective_chunk = smaller
                rates = mt5.copy_rates_from_pos(symbol, timeframe, pos, requested_count)

            if rates is None:
                if pos > 0:
                    logging.info(
                        "Reached end-of-history for %s tf=%s at pos=%s (MT5 error=%s).",
                        symbol,
                        timeframe,
                        pos,
                        err,
                    )
                else:
                    logging.error(
                        "No rates for %s tf=%s (pos=%s). MT5 error=%s. Skipping this symbol/timeframe.",
                        symbol,
                        timeframe,
                        pos,
                        err,
                    )
                break

        if len(rates) == 0:
            break

        df = pd.DataFrame(rates)
        all_chunks.append(df)

        if len(rates) < requested_count:
            break

        pos += len(rates)
        time.sleep(RATE_LIMIT_SLEEP_SECONDS)

    if not all_chunks:
        return pd.DataFrame(columns=["ts", "open", "high", "low", "close", "volume"])

    out = pd.concat(all_chunks, ignore_index=True)

    # MT5 returns time as unix seconds in column 'time'
    out["ts"] = pd.to_datetime(out["time"], unit="s")

    # Standardize columns to match existing dataset
    out = out[["ts", "open", "high", "low", "close", "tick_volume"]].rename(
        columns={"tick_volume": "volume"}
    )

    # copy_rates_from_pos returns from most recent backwards; reverse into chronological order
    out = out.sort_values("ts").reset_index(drop=True)

    return out


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download all available historical data from MT5 into ALL_TIME_DATA")
    parser.add_argument("--path", dest="path", default=None, help="Path to MT5 terminal64.exe (use forward slashes)")
    parser.add_argument("--login", dest="login", type=int, default=None, help="MT5 login (overrides MT5_LOGIN env)")
    parser.add_argument("--password", dest="password", default=None, help="MT5 password (overrides MT5_PASSWORD env)")
    parser.add_argument("--server", dest="server", default=None, help="MT5 server (overrides MT5_SERVER env)")
    return parser.parse_args()


def output_path(project_root: str, timeframe_key: str, symbol_name: str) -> str:
    folder = TIMEFRAME_FOLDERS[timeframe_key]
    fname = f"{symbol_name}_{timeframe_key}.csv"
    return os.path.join(project_root, OUTPUT_BASE_DIRNAME, folder, fname)


def save_csv(df: pd.DataFrame, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)

    # Match a simple CSV format: header with ts,open,high,low,close,volume and ISO timestamps
    df_to_save = df.copy()
    df_to_save["ts"] = df_to_save["ts"].dt.strftime("%Y-%m-%d %H:%M")

    df_to_save.to_csv(path, index=False)


def build_symbol_list() -> List[str]:
    # Flatten and de-duplicate while preserving order
    combined = FOREX_SYMBOLS + CRYPTO_SYMBOLS + STOCK_SYMBOLS + METAL_SYMBOLS
    seen = set()
    out = []
    for s in combined:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def main() -> int:
    setup_logging()

    args = parse_args()

    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    logging.info("Project root: %s", project_root)

    if not connect_mt5(cli_login=args.login, cli_password=args.password, cli_server=args.server, cli_path=args.path):
        return 1

    try:
        universe = get_symbol_universe()
        if not universe:
            logging.error("No symbols returned by MT5: %s", mt5.last_error())
            return 1

        requested_symbols = build_symbol_list()
        logging.info("Requested symbols: %d", len(requested_symbols))

        resolved: List[ResolvedSymbol] = []
        skipped: List[str] = []

        for s in requested_symbols:
            r = resolve_symbol(s, universe)
            if r is None:
                skipped.append(s)
                continue

            if not ensure_symbol_selected(r.resolved):
                skipped.append(s)
                continue

            resolved.append(r)

        if skipped:
            logging.warning("Skipped (not available / cannot select): %d", len(skipped))
            logging.warning("Skipped symbols: %s", ", ".join(skipped))

        logging.info("Resolved & selectable symbols: %d", len(resolved))

        for tf_key, tf in TIMEFRAMES.items():
            logging.info("Downloading timeframe: %s", tf_key)

            for r in resolved:
                symbol = r.resolved
                out_path = output_path(project_root, tf_key, symbol)

                try:
                    df = fetch_all_rates(symbol, tf, chunk_bars=CHUNK_BARS)
                except Exception as e:
                    logging.exception("Failed download %s tf=%s: %s", symbol, tf_key, e)
                    continue

                if df.empty:
                    logging.warning("No data for %s tf=%s", symbol, tf_key)
                    continue

                try:
                    save_csv(df, out_path)
                except Exception as e:
                    logging.exception("Failed to save %s: %s", out_path, e)
                    continue

                logging.info(
                    "Saved %s tf=%s | rows=%d | range=%s -> %s",
                    symbol,
                    tf_key,
                    len(df),
                    df["ts"].iloc[0],
                    df["ts"].iloc[-1],
                )

            logging.info("Completed timeframe: %s", tf_key)

        logging.info("All downloads completed")
        return 0

    finally:
        mt5.shutdown()


if __name__ == "__main__":
    raise SystemExit(main())
