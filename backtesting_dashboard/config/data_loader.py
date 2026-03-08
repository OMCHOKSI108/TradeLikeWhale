import os
import re
import pandas as pd
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Union
import streamlit as st
import logging

# Configure logging
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------------------
ALL_TIME_DATA_DIR = "ALL_TIME_DATA"
TIMEFRAME_FOLDERS = {
    "1min": "1min_time",
    "5min": "5min_time",
    "15min": "15min_time",
    "30min": "30min_time",
    "1hr": "1hr_time",
    "4hr": "4hr_time",
    "1day": "1day_time",
}
TIMEFRAME_MT5_MAP = {
    "1min": 1,
    "5min": 5,
    "15min": 15,
    "30min": 30,
    "1hr": 60,
    "4hr": 240,
    "1day": 1440,
}

# Symbol suffix/prefix patterns to normalize
COMMON_SUFFIXES = ["#", ".i", "_i", ".m", "_m"]
COMMON_PREFIXES = ["", "m", "micro", "nano"]


# --------------------------------------------------------------------------------------
# Symbol resolution
# --------------------------------------------------------------------------------------
def normalize_symbol(symbol: str) -> str:
    """Normalize user-provided symbol to match stored filenames."""
    # Remove whitespace
    symbol = symbol.strip().upper()
    # Try common variations
    candidates = [symbol]
    for suffix in COMMON_SUFFIXES:
        candidates.append(symbol + suffix)
    for prefix in COMMON_PREFIXES:
        candidates.append(prefix + symbol)
    return candidates


def resolve_symbol(user_symbol: str) -> Optional[str]:
    """
    Resolve user symbol to actual stored symbol.
    Returns first match found in data directory.
    """
    candidates = normalize_symbol(user_symbol)
    for timeframe_folder in TIMEFRAME_FOLDERS.values():
        path = os.path.join(ALL_TIME_DATA_DIR, timeframe_folder)
        if not os.path.isdir(path):
            continue
        for fname in os.listdir(path):
            if not fname.lower().endswith(".csv"):
                base = os.path.splitext(fname)[0]
                if base in candidates:
                    logger.info(f"Resolved symbol '{user_symbol}' to '{base}'")
                    return base
    logger.warning(f"Symbol '{user_symbol}' not found in data directory")
    return None


# --------------------------------------------------------------------------------------
# File path utilities
# --------------------------------------------------------------------------------------
def symbol_path(symbol: str, timeframe_key: str) -> str:
    """Construct full path to symbol CSV."""
    folder = TIMEFRAME_FOLDERS[timeframe_key]
    fname = f"{symbol}_{timeframe_key}.csv"
    return os.path.join(ALL_TIME_DATA_DIR, folder, fname)


def validate_file_exists(symbol: str, timeframe_key: str) -> bool:
    """Check if symbol CSV exists and is non-empty."""
    path = symbol_path(symbol, timeframe_key)
    if not os.path.isfile(path):
        return False
    if os.path.getsize(path) == 0:
        logger.warning(f"Empty file: {path}")
        return False
    return True


# --------------------------------------------------------------------------------------
# Robust CSV loading
# --------------------------------------------------------------------------------------
def load_csv_robust(path: str) -> pd.DataFrame:
    """
    Load CSV with robust handling for malformed first rows.
    Returns clean DataFrame with proper dtypes.
    """
    try:
        # Try standard read first
        df = pd.read_csv(path)
        # Validate required columns
        required = {"ts", "open", "high", "low", "close", "volume"}
        if not required.issubset(df.columns):
            raise ValueError(f"Missing required columns: {required - set(df.columns)}")
        # Ensure dtypes
        df["ts"] = pd.to_datetime(df["ts"], errors="coerce")
        numeric_cols = ["open", "high", "low", "close", "volume"]
        for col in numeric_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        # Drop rows with invalid timestamps
        df = df.dropna(subset=["ts"])
        df = df.sort_values("ts").reset_index(drop=True)
        return df
    except Exception as e:
        # Try to handle malformed first line (some old files have data + header in line 1)
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            # Find header line
            header_idx = None
            for i, line in enumerate(lines[:10]):
                if "ts,open,high,low,close,volume" in line.replace("\t", ",").replace(" ", ",):
                    header_idx = i
                    break
            if header_idx is None:
                raise ValueError(f"Header not found in {path}")
            # Read from header_idx onward
            df = pd.read_csv(path, skiprows=header_idx, header=0)
            # Fix column names if first column is empty due to leading comma
            if df.columns[0] == "":
                df = df.iloc[:, 1:]
                df.columns = ["ts", "open", "high", "low", "close", "volume"]
            # Ensure dtypes
            df["ts"] = pd.to_datetime(df["ts"], errors="coerce")
            numeric_cols = ["open", "high", "low", "close", "volume"]
            for col in numeric_cols:
                df[col] = pd.to_numeric(df[col], errors="coerce")
            df = df.dropna(subset=["ts"])
            df = df.sort_values("ts").reset_index(drop=True)
            logger.info(f"Loaded {path} using robust parser (header at line {header_idx})")
            return df
        except Exception as e2:
            logger.error(f"Failed to load {path}: {e2}")
            raise ValueError(f"Unable to parse CSV file: {path}") from e2


# --------------------------------------------------------------------------------------
# Date range detection
# --------------------------------------------------------------------------------------
def detect_date_range(symbol: str, timeframe_key: str) -> Tuple[datetime, datetime]:
    """
    Detect actual available date range for a symbol/timeframe.
    Returns (min_ts, max_ts).
    """
    path = symbol_path(symbol, timeframe_key)
    if not validate_file_exists(symbol, timeframe_key):
        raise FileNotFoundError(f"Data file not found: {path}")
    df = load_csv_robust(path)
    if df.empty:
        raise ValueError(f"No data available for {symbol} {timeframe_key}")
    min_ts = df["ts"].min()
    max_ts = df["ts"].max()
    logger.info(f"Detected date range for {symbol} {timeframe_key}: {min_ts} → {max_ts}")
    return min_ts, max_ts


# --------------------------------------------------------------------------------------
# Public API with caching
# --------------------------------------------------------------------------------------
@st.cache_data(show_spinner=True, ttl=600)
def list_symbols() -> List[str]:
    """Cached list of unique symbols found in ALL_TIME_DATA/."""
    symbols = set()
    for tf_dir in TIMEFRAME_FOLDERS.values():
        path = os.path.join(ALL_TIME_DATA_DIR, tf_dir)
        if not os.path.isdir(path):
            continue
        for fname in os.listdir(path):
            if fname.lower().endswith(".csv"):
                base = os.path.splitext(fname)[0]
                # Remove timeframe suffix
                symbol = base.rsplit("_", 1)[0]
                symbols.add(symbol)
    result = sorted(symbols)
    logger.info(f"Found {len(result)} symbols: {result[:10]}...")
    return result


@st.cache_data(show_spinner=True, ttl=600)
def resolve_symbol_cached(user_symbol: str) -> Optional[str]:
    """Cached symbol resolution."""
    return resolve_symbol(user_symbol)


@st.cache_data(show_spinner=True, ttl=600)
def get_date_range(symbol: str, timeframe_key: str) -> Tuple[datetime, datetime]:
    """Cached date range detection."""
    return detect_date_range(symbol, timeframe_key)


@st.cache_data(show_spinner=True, ttl=600)
def load_data_filtered(
    symbol: str,
    timeframe_key: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    allow_forward_fill: bool = False,
) -> pd.DataFrame:
    """
    Load data with optional date filtering and forward fill.
    Returns metadata dict with coverage info.
    """
    # Resolve symbol
    resolved = resolve_symbol_cached(symbol)
    if not resolved:
        raise FileNotFoundError(f"Symbol '{symbol}' not found in data directory")
    # Validate file
    if not validate_file_exists(resolved, timeframe_key):
        raise FileNotFoundError(f"Data file not found or empty for {resolved} {timeframe_key}")
    # Load data
    path = symbol_path(resolved, timeframe_key)
    df = load_csv_robust(path)
    # Filter by date range
    if start_date:
        df = df[df["ts"] >= start_date]
    if end_date:
        df = df[df["ts"] <= end_date]
    # Forward fill missing bars if requested (for portfolio alignment)
    if allow_forward_fill and not df.empty:
        full_range = pd.date_range(df["ts"].min(), df["ts"].max(), freq="1min")
        df = df.set_index("ts").reindex(full_range).reset_index()
    # Log coverage
    actual_start = df["ts"].min() if not df.empty else None
    actual_end = df["ts"].max() if not df.empty else None
    logger.info(f"Loaded {resolved} {timeframe_key}: {len(df)} rows, range {actual_start} → {actual_end}")
    return df


# --------------------------------------------------------------------------------------
# Multi-asset utilities
# --------------------------------------------------------------------------------------
def load_multiple_symbols(
    symbols: List[str],
    timeframe_key: str,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    require_overlap: bool = True,
) -> Dict[str, pd.DataFrame]:
    """
    Load multiple symbols, optionally requiring overlapping date range.
    Returns dict of DataFrames.
    """
    data = {}
    ranges = {}
    for sym in symbols:
        resolved = resolve_symbol_cached(sym)
        if not resolved:
            logger.warning(f"Skipping missing symbol: {sym}")
            continue
        try:
            df = load_data_filtered(resolved, timeframe_key, start_date, end_date)
            data[sym] = df
            ranges[sym] = (df["ts"].min(), df["ts"].max())
        except Exception as e:
            logger.error(f"Failed to load {sym}: {e}")
            continue
    # Check overlap if required
    if require_overlap and len(ranges) > 1:
        starts = [r[0] for r in ranges.values()]
        ends = [r[1] for r in ranges.values()]
        common_start = max(starts)
        common_end = min(ends)
        if common_start > common_end:
            logger.warning("No overlapping date range across selected symbols")
            # Adjust to common overlap
            for sym in data:
                overlap_df = data[sym][(data[sym]["ts"] >= common_start) & (data[sym]["ts"] <= common_end)]
                data[sym] = overlap_df
    logger.info(f"Loaded {len(data)} symbols with{' overlapping' if require_overlap else ' independent'} ranges")
    return data


# --------------------------------------------------------------------------------------
# Metadata utilities
# --------------------------------------------------------------------------------------
def get_data_metadata(symbol: str, timeframe_key: str) -> Dict[str, Union[datetime, int, str]]:
    """Return metadata about available data."""
    try:
        min_ts, max_ts = get_date_range(symbol, timeframe_key)
        path = symbol_path(symbol, timeframe_key)
        rows = len(load_data_filtered(symbol, timeframe_key))
        return {
            "symbol": symbol,
            "timeframe": timeframe_key,
            "start_date": min_ts,
            "end_date": max_ts,
            "rows": rows,
            "file_path": path,
            "file_size_mb": os.path.getsize(path) / (1024*1024),
        }
    except Exception as e:
        logger.error(f"Failed metadata for {symbol} {timeframe_key}: {e}")
        return {
            "symbol": symbol,
            "timeframe": timeframe_key,
            "error": str(e),
        }


def validate_symbol_timeframe(symbol: str, timeframe_key: str) -> bool:
    """Check if symbol/timeframe combination exists and is valid."""
    try:
        get_date_range(symbol, timeframe_key)
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------------------
# Example usage
# --------------------------------------------------------------------------------------
if __name__ == "__main__":
    # Test symbol resolution
    print("Symbols:", list_symbols())
    print("Resolved EURUSD:", resolve_symbol("EURUSD"))
    # Test date range
    try:
        start, end = get_date_range("EURUSD#", "1min")
        print(f"EURUSD# 1min range: {start} → {end}")
    except Exception as e:
        print(f"Error: {e}")
