# Watchlist & Live MT5 Market Quotes Design

**Date:** 2026-12-07  
**Status:** Proposed (pending user review)  
**Path Classification:** Architectural

---

## 1. Goal & Scope

Add a **Watchlist** feature to TradeLikeWhale that:
1. Fetches live prices, available symbols, and current-day change (`+`/`-` in absolute price and `%`) directly from the connected **MT5 terminal** via `mt5-gateway` (and supports `PaperBroker` in paper mode).
2. Persists the user's pinned Watchlist symbols in PostgreSQL (`RuntimeState`) with curated defaults (`EURUSD`, `GBPUSD`, `USDJPY`, `BTCUSD#`, `ETHUSD#`, `GOLD.i#`).
3. Provides a **search bar** across all available MT5 symbols so the user can find any broker symbol and add/remove it from their Watchlist.
4. Displays crisp, self-contained **asset icons** ("Symbols from Web" style) — including a custom **Gold Biscuit / Bullion Bar** SVG for Gold (`GOLD*`/`XAU*`/`GAU*`), Silver Bar for Silver, paired currency badges for FX, crypto emblems for digital assets, and commodity/index/stock badges.
5. Appears both as a dedicated **Watchlist** page (`/dashboard/watchlist`) in the sidebar and as a compact **Watchlist summary card** on Overview (`/dashboard`).

### Non-Goals
- No order placement from the Watchlist (opening new trades remains governed by the existing Trading Worker & ActivationGate).
- No external third-party market-data APIs; MT5 (or `PaperBroker` in paper mode) is the single source of truth.
- No direct `backend/api` → `mt5-gateway` HTTP calls, preserving the architecture boundaries enforced by `backend/scripts/check_architecture.py`.

---

## 2. Architecture & Data Flow

```text
MT5 Terminal
  │ (ticks + D1 bars + symbols_get)
  ▼
MT5 Gateway (backend/brokers/mt5/gateway/)
  │  GET /v1/quotes?symbols=...   (batched symbol_select + tick + 2x D1 rates)
  │  GET /v1/symbols               (all SYMBOL_TRADE_MODE_FULL symbols)
  ▼
GatewayBroker / PaperBroker (integrations/)
  │
  ▼
Trading Worker (backend/worker/monitoring/watchlist.py)
  │  Throttled every ~1.0s; catches errors without halting trading loop
  │  Reads RuntimeState("watchlist") -> fetches quotes -> writes RuntimeState("watchlist_quotes")
  │  Refreshes RuntimeState("symbols") every 30s
  ▼
PostgreSQL (runtime_state table)
  │
  ▼
FastAPI API (backend/api/routes/watchlist.py, backend/api/routes/symbols.py)
  │  GET /api/watchlist        (no-store; returns pinned items + live quotes + stale flag)
  │  PUT /api/watchlist        (replaces/reorders pinned symbols, max 30)
  │  POST /api/watchlist/symbols / DELETE /api/watchlist/symbols?symbol=...
  │  GET /api/symbols/search?q=...
  ▼
Next.js Dashboard (frontend/)
  ├── /dashboard/watchlist     (1s polling, search bar, full Watchlist table)
  └── /dashboard               (compact Watchlist summary card linking to /dashboard/watchlist)
```

### Dependency & File-Size Compliance
- `backend/brokers/mt5/gateway/` remains the only package importing `MetaTrader5`.
- `backend/api/` reads/writes `backend.shared.persistence` only; never imports `backend.worker` or `integrations`.
- All new and modified `.py`, `.ts`, and `.tsx` files will stay under the **150-line preferred limit** (hard limit: 200 lines) checked by `backend/scripts/check_architecture.py`.

---

## 3. Component Breakdown

### 3.1 MT5 Gateway (`backend/brokers/mt5/gateway/`)
- **`reads.py` & `main.py`:**
  - Extract a shared `_resolve_symbol(mt5, symbol)` helper used by both `metadata()` and the new `quotes()` function. It checks `symbol` directly first, then falls back through common broker suffixes (`#`, `m`, `+`, `.pro`, `_i`, `c`, `.i#`) and Gold/Silver aliases (`GOLD.i#`, `XAUUSD`, `XAUUSD#`, `SILVER.i#`, `XAGUSD`) so defaults like `GOLD` or `EURUSD` resolve cleanly regardless of broker suffix.
  - Add `reads.quotes(symbols: list[str])`:
    - Caps batch size (e.g., max 50 symbols) to protect the MT5 terminal.
    - For each symbol: resolves broker symbol, calls `mt5.symbol_select(resolved, True)`, fetches `mt5.symbol_info(resolved)`, `mt5.symbol_info_tick(resolved)`, and `mt5.copy_rates_from_pos(resolved, mt5.TIMEFRAME_D1, 0, 2)`.
    - **Daily change formula:**
      - `price = float(tick.bid)` (fallback `tick.last` or `tick.ask` if `bid <= 0`).
      - `reference = float(rates[-2]["close"])` when `len(rates) >= 2`, else `float(rates[-1]["open"])` when `len(rates) == 1`, else `None`.
      - `change = price - reference` and `change_percent = (change / reference) * 100` when `reference` is finite and `> 0`.
      - Returns `{symbol, broker_symbol, bid, ask, price, spread, digits, day_open, prev_close, change, change_percent, server_time, available}`. If a symbol is unavailable on the terminal, returns `{symbol, available: false}` instead of failing the whole batch.
  - Expose `GET /v1/quotes?symbols=...` on the authenticated `/v1/{operation}` router in `backend/brokers/mt5/gateway/main.py`.

### 3.2 Broker Adapters (`backend/brokers/mt5/client/broker.py`, `backend/brokers/paper/broker.py`)
- **`GatewayBroker.quotes(symbols: list[str])`:** Calls `self.read("quotes", symbols=",".join(symbols))`.
- **`PaperBroker.quotes(symbols: list[str])`:** Reads live quotes from `self.state["quotes"]` (or falls back to the tail of `load_candles` if available) and computes deterministic `bid`, `ask`, `price`, `change`, and `change_percent` against the previous daily close/open so Watchlist works in paper mode and tests without MT5.

### 3.3 Trading Worker (`backend/worker/monitoring/`, `backend/worker/trading/runtime.py`)
- Create `backend/worker/monitoring/watchlist.py` (`publish_watchlist(runtime)`):
  - Runs inside `TradingRuntime.tick()` throttled to every `1.0` second (`time.monotonic() - runtime.last_watchlist_sync >= 1.0`).
  - Reads pinned symbols from `RuntimeState("watchlist")` (defaulting to `DEFAULT_WATCHLIST`).
  - Calls `runtime.broker.quotes(symbols)` inside a `try/except Exception` block so a transient gateway/quote failure logs a warning and updates `"error"` in `watchlist_quotes` without stopping `runtime.gate` or interrupting trading.
  - Writes `RuntimeState("watchlist_quotes", {"items": items, "updated_at": utc_iso, "mode": mode, "error": None})`.
- In `backend/worker/monitoring/snapshot.py` (`synchronize(runtime)`), refresh `write_state("symbols", runtime.broker.symbols())` periodically (every 30s alongside deal sync) so newly enabled broker symbols appear in search without restarting the worker.

### 3.4 API Routes (`backend/api/routes/watchlist.py`, `backend/api/routes/symbols.py`, `backend/api/main.py`)
- **`backend/api/routes/watchlist.py`:**
  - `DEFAULT_WATCHLIST = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#", "GOLD.i#"]`
  - `GET /api/watchlist` (`Cache-Control: no-store`):
    - Returns `{ "symbols": [...], "items": [...], "stale": bool, "updated_at": str | None, "mode": str | None, "error": str | None }`.
    - `stale` is `True` if `watchlist_quotes.updated_at` is missing or older than 15 seconds.
    - Ensures every pinned symbol appears in `items` (merging live quote data if available, or an `"unavailable"` placeholder while awaiting the first worker tick).
  - `PUT /api/watchlist`: Replaces the ordered pinned symbols list (validated: `1..30` unique symbols matching `^[A-Za-z0-9#._+\-\s]{1,64}$`).
  - `POST /api/watchlist/symbols`: Adds a symbol to the pinned Watchlist (idempotent, enforces max 30 symbols).
  - `DELETE /api/watchlist/symbols?symbol=...`: Removes a symbol from the pinned Watchlist (uses query param so symbols with `#` like `BTCUSD#` or `GOLD.i#` work cleanly).
- **`backend/api/routes/symbols.py`:**
  - Enhance `/symbols` and `/symbols/search` to support `limit` (default `50`, max `200`) and return matched symbols from `RuntimeState("symbols")` (which holds the full MT5 symbol list synced by the worker), prioritizing prefix/exact matches before substring matches so searching 1,400+ MT5 symbols feels instant.

### 3.5 Frontend (`frontend/src/`)
- **Navigation (`components/layout/DashboardLayout.tsx`):** Add `Watchlist` (`/dashboard/watchlist`) in the sidebar.
- **Asset Icons (`components/SymbolIcon.tsx` + `components/symbolIconGlyphs.tsx`):**
  - Resolves any symbol string (handling broker suffixes like `#`, `.i#`, `m`, `.pro`) to a crisp inline SVG icon:
    - **Gold (`GOLD`, `XAU`, `GAU`):** Custom faceted **Gold Biscuit / Bullion Bar** SVG (`#F59E0B` / `#FCD34D` / `#B45309` metallic bevels).
    - **Silver (`SILVER`, `XAG`):** Custom **Silver Bullion Bar** SVG.
    - **Other Metals (`XPT`, `XPD`, `PLAT`, `PALL`, `HGCOP`):** Metallic bar/ingot SVG.
    - **Energy (`OIL`, `BRENT`, `NGAS`, `GSOIL`):** Oil barrel / droplet SVG.
    - **Agri Commodities (`CORN`, `WHEAT`, `COFFE`, `COCOA`, `SUGAR`, `COTTO`, `SBEAN`):** Commodity leaf/grain SVG.
    - **Crypto (`BTC`, `ETH`, `SOL`, `XRP`, `ADA`, `DOGE`, `DOT`, `LINK`, `LTC`, `AVAX`, etc.):** Coin badge SVG with asset symbol/monogram.
    - **Forex (`EURUSD`, `GBPUSD`, `USDJPY`, etc.):** Dual overlapping circular currency badges (color-coded currency codes/flags for base & quote currencies).
    - **Indices & Stocks:** Clean monogram/chart badge (`US30`, `US100`, `GER40`, `Apple`, `Tesla`, etc.).
- **Data Hook (`hooks/useWatchlist.ts`):**
  - `useWatchlist()`: TanStack Query polling `GET /api/watchlist` every `1000ms`.
  - `useSymbolSearch(query)`: Debounced query (`200ms`) against `GET /api/symbols/search?q=...&limit=30`, falling back/supplementing with `MT5_SYMBOLS` client list only if the worker has not synced yet, clearly indicating broker availability.
  - `useAddWatchlistSymbol()` & `useRemoveWatchlistSymbol()`: Mutations invalidating `['watchlist']` and surfacing inline errors (never `alert()`).
- **Dedicated Page (`app/dashboard/watchlist/page.tsx` & `_WatchlistPage/`):**
  - `WatchlistSearchBar.tsx`: Search input with keyboard navigation / dropdown results showing `SymbolIcon`, symbol name, and `+ Add` / `Added` button.
  - `WatchlistTable.tsx`: Displays `SymbolIcon`, symbol + asset category tag, `Bid`, `Ask`, `Spread`, `Day Change` (`+12.40` / `-0.0025` and `+0.48%` / `-0.19%` in `--trade-long` green / `--trade-short` red), and a remove button. Shows clear empty/disconnected/stale states.
- **Overview Summary Card (`app/dashboard/_DashboardPage/WatchlistSummaryCard.tsx`):**
  - Rendered inside `DashboardPageSection4.tsx`, showing up to 6 pinned Watchlist items with `SymbolIcon`, live price, and daily `+`/`-` number & `%`, plus a link to `/dashboard/watchlist`.

---

## 4. Error Handling & Edge Cases

- **Gateway offline / MT5 disconnected:** Worker catches errors in `publish_watchlist`, preserves the last known prices or marks `stale: true` after 15s, and displays a non-intrusive status banner in the Watchlist UI without crashing or stopping trading.
- **Symbol not found on broker:** Gateway marks that single symbol `available: false` in the batch response; UI renders `Unavailable` instead of breaking the whole table.
- **Zero or missing `D1` history:** Falls back to `today_open`, or displays `—` if no reference price exists (no `NaN`/`Infinity` in JSON).
- **Duplicate/invalid symbol input:** Validated via Pydantic on `POST`/`PUT` (`422` on invalid characters or `> 30` symbols).

---

## 5. Testing & Verification Plan

1. **Unit & Integration Tests (`backend/tests/`):**
   - `backend/tests/unit/test_gateway_quotes.py`: Mock MT5 terminal verifying `_resolve_symbol`, `reads.quotes()` daily change math (`prev_close` vs `day_open`), unavailable symbol handling, and `GET /v1/quotes` auth.
   - `backend/tests/unit/test_paper_quotes.py`: `PaperBroker.quotes()` behavior.
   - `backend/tests/integration/test_watchlist_api.py`: `GET /api/watchlist`, `PUT /api/watchlist`, `POST /api/watchlist/symbols`, `DELETE /api/watchlist/symbols/{symbol}`, `GET /api/symbols/search`, validation errors, and `Cache-Control: no-store`.
   - `backend/tests/integration/test_worker_watchlist.py`: `publish_watchlist` populates `RuntimeState("watchlist_quotes")` and does not stop `ActivationGate` if `broker.quotes` raises.
2. **Checks:**
   - `python3 backend/scripts/check_architecture.py` (0 errors)
   - `python3 -m ruff check .`
   - `python3 -m pytest`
   - `cd frontend && npm run lint -- --max-warnings=0 && npm run typecheck && npm run build`
