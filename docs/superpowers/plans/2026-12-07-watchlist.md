# Watchlist & Live MT5 Market Quotes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a database-persisted Watchlist with live MT5 quotes, current-day `+`/`-` price and percentage change, all-symbol MT5 search, and self-contained asset icons (including a Gold Biscuit bar for Gold) across the Gateway, Worker, API, and Next.js Dashboard.

**Architecture:** The MT5 Gateway exposes a batched `GET /v1/quotes` endpoint reading live ticks and `D1` bars. The Trading Worker polls `broker.quotes()` every ~1s in a non-fatal helper and stores snapshots in PostgreSQL `RuntimeState("watchlist_quotes")`, while periodically syncing `RuntimeState("symbols")`. FastAPI serves `/api/watchlist` and `/api/symbols/search`, and Next.js renders `/dashboard/watchlist` plus an Overview summary card with 1s polling and custom SVG icons.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Pydantic, httpx, pytest, Next.js 16, React 19, TanStack Query, Tailwind CSS v4, TypeScript.

**Spec:** [2026-12-07-watchlist-design.md](file:///home/omchoksi/workspace/trade/tradelikewhale/docs/superpowers/specs/2026-12-07-watchlist-design.md)

## Global Constraints

- Every `.py`, `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.css` file must be `<= 200` lines (target `<= 150` lines) per `backend/scripts/check_architecture.py`.
- Only `backend/brokers/mt5/gateway/` may import `MetaTrader5`.
- `backend/api/` must never import `backend.worker` or `integrations`.
- `core/` must never import `apps`, `integrations`, or `backend.shared.persistence`.
- All live read endpoints returning quote/position state must set `Cache-Control: no-store`.
- No `alert()` dialogs in frontend; surface inline error states.

---

### Task 1: MT5 Gateway Batched Quotes Endpoint (`reads.py`, `main.py`, `GatewayBroker`)

**Files:**
- Modify: `backend/brokers/mt5/gateway/reads.py`
- Modify: `backend/brokers/mt5/gateway/main.py`
- Modify: `backend/brokers/mt5/client/broker.py`
- Test: `backend/tests/unit/test_gateway_quotes.py`

**Interfaces:**
- Produces:
  - `backend.brokers.mt5.gateway.reads.quotes(symbols: list[str]) -> list[dict]`
  - `GET /v1/quotes?symbols=EURUSD,GOLD` -> `list[dict]`
  - `GatewayBroker.quotes(symbols: list[str]) -> list[dict]`

- [ ] **Step 1: Write the failing test `backend/tests/unit/test_gateway_quotes.py`**
  Tests `_resolve_symbol` (exact match + Gold alias/suffix fallback), `reads.quotes()` positive and negative daily change against `prev_close`, single-bar `day_open` fallback, unavailable symbol isolation, `GET /v1/quotes` auth & routing, and `GatewayBroker.quotes()`.
- [ ] **Step 2: Run test to verify it fails**
  Run: `python3 -m pytest backend/tests/unit/test_gateway_quotes.py -v`
- [ ] **Step 3: Implement `_resolve_symbol`, `reads.quotes`, `/v1/quotes` route, and `GatewayBroker.quotes`**
  Keep `reads.py` and `main.py` under 150 lines.
- [ ] **Step 4: Run test to verify it passes**
  Run: `python3 -m pytest backend/tests/unit/test_gateway_quotes.py -v`

---

### Task 2: PaperBroker Quotes & Trading Worker Watchlist Publisher

**Files:**
- Modify: `backend/brokers/paper/broker.py`
- Create: `backend/worker/monitoring/watchlist.py`
- Modify: `backend/worker/monitoring/snapshot.py`
- Modify: `backend/worker/trading/runtime.py`
- Test: `backend/tests/unit/test_paper_quotes.py`
- Test: `backend/tests/integration/test_worker_watchlist.py`

**Interfaces:**
- Consumes: `broker.quotes(symbols: list[str])`
- Produces:
  - `DEFAULT_WATCHLIST = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#", "GOLD.i#"]`
  - `backend.worker.monitoring.watchlist.publish_watchlist(runtime) -> None`
  - `RuntimeState("watchlist_quotes")` schema: `{"items": list[dict], "updated_at": str, "mode": str, "error": str | None}`

- [ ] **Step 1: Write failing tests `backend/tests/unit/test_paper_quotes.py` and `backend/tests/integration/test_worker_watchlist.py`**
  Verify `PaperBroker.quotes()` returns bid/ask/price/change/change_percent (and `available: False` when unquoted), `publish_watchlist()` writes `watchlist_quotes`, and a failing `broker.quotes()` records `"error"` without disabling `runtime.gate`.
- [ ] **Step 2: Run tests to verify they fail**
  Run: `python3 -m pytest backend/tests/unit/test_paper_quotes.py backend/tests/integration/test_worker_watchlist.py -v`
- [ ] **Step 3: Implement `PaperBroker.quotes`, `backend/worker/monitoring/watchlist.py`, `synchronize()` symbol refresh, and `TradingRuntime.tick()` hook**
- [ ] **Step 4: Run tests to verify they pass**
  Run: `python3 -m pytest backend/tests/unit/test_paper_quotes.py backend/tests/integration/test_worker_watchlist.py -v`

---

### Task 3: API Watchlist Routes & Enhanced MT5 Symbol Search

**Files:**
- Create: `backend/api/routes/watchlist.py`
- Modify: `backend/api/routes/symbols.py`
- Modify: `backend/api/main.py`
- Test: `backend/tests/integration/test_watchlist_api.py`

**Interfaces:**
- Produces:
  - `GET /api/watchlist` (`Cache-Control: no-store`) -> `{"symbols": list[str], "items": list[dict], "stale": bool, "updated_at": str | None, "mode": str | None, "error": str | None}`
  - `PUT /api/watchlist` body `{"symbols": list[str]}` -> same shape
  - `POST /api/watchlist/symbols` body `{"symbol": str}` -> same shape
  - `DELETE /api/watchlist/symbols?symbol=...` -> same shape
  - `GET /symbols` and `GET /api/symbols/search?q=...&limit=50` -> prefix-prioritized matches

- [ ] **Step 1: Write failing test `backend/tests/integration/test_watchlist_api.py`**
  Test default watchlist response, `Cache-Control: no-store`, adding/removing `#`-suffixed symbols (`GOLD.i#`, `BTCUSD#`), max-30 validation (`422`), stale detection, and prefix-first symbol search.
- [ ] **Step 2: Run test to verify it fails**
  Run: `python3 -m pytest backend/tests/integration/test_watchlist_api.py -v`
- [ ] **Step 3: Implement `backend/api/routes/watchlist.py`, update `backend/api/routes/symbols.py`, and mount router in `backend/api/main.py`**
- [ ] **Step 4: Run test to verify it passes**
  Run: `python3 -m pytest backend/tests/integration/test_watchlist_api.py -v`

---

### Task 4: Frontend Asset Icons (`SymbolIcon`) & Watchlist Data Hook

**Files:**
- Create: `frontend/src/components/symbolIconGlyphs.tsx`
- Create: `frontend/src/components/SymbolIcon.tsx`
- Create: `frontend/src/hooks/useWatchlist.ts`

**Interfaces:**
- Produces:
  - `SymbolIcon({ symbol, size })` with Gold Biscuit bar (`GOLD`/`XAU`/`GAU`), Silver bar (`SILVER`/`XAG`), Oil barrel, Agri leaf, Crypto coins, Dual FX currency badges, Index/Stock badges.
  - `useWatchlist()`, `useSymbolSearch(query)`, `useAddWatchlistSymbol()`, `useRemoveWatchlistSymbol()`.

- [ ] **Step 1: Create `symbolIconGlyphs.tsx` and `SymbolIcon.tsx`** (each `<= 150` lines).
- [ ] **Step 2: Create `useWatchlist.ts`** (`<= 120` lines, 1s polling, debounced search, query invalidation).

---

### Task 5: Watchlist Page (`/dashboard/watchlist`), Sidebar Navigation & Overview Summary Card

**Files:**
- Modify: `frontend/src/components/layout/DashboardLayout.tsx`
- Create: `frontend/src/app/dashboard/watchlist/_WatchlistPage/useWatchlistPageState.tsx`
- Create: `frontend/src/app/dashboard/watchlist/_WatchlistPage/WatchlistSearchBar.tsx`
- Create: `frontend/src/app/dashboard/watchlist/_WatchlistPage/WatchlistTable.tsx`
- Create: `frontend/src/app/dashboard/watchlist/page.tsx`
- Create: `frontend/src/app/dashboard/_DashboardPage/WatchlistSummaryCard.tsx`
- Modify: `frontend/src/app/dashboard/_DashboardPage/DashboardPageSection4.tsx`

- [ ] **Step 1: Add Watchlist nav link in `DashboardLayout.tsx`**
- [ ] **Step 2: Create `_WatchlistPage/` hook, search bar, table, and `watchlist/page.tsx`** (each `<= 150` lines).
- [ ] **Step 3: Create `WatchlistSummaryCard.tsx` and render it in `DashboardPageSection4.tsx`**.

---

### Task 6: Full Repo Verification

- [ ] Run `python3 backend/scripts/check_architecture.py` (expect 0 errors)
- [ ] Run `python3 -m ruff check .`
- [ ] Run `python3 -m pytest`
- [ ] Run `cd frontend && npm run lint -- --max-warnings=0 && npm run typecheck && npm run build`
