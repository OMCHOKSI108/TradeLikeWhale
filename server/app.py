
import logging
import time
import threading
from datetime import timedelta, datetime
import os
from pathlib import Path
try:
    import MetaTrader5 as mt5
except Exception:  # pragma: no cover
    mt5 = None
from fastapi import FastAPI, Depends, HTTPException, status, Request, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi.responses import JSONResponse

from server.auth import Token, create_access_token, verify_token, ACCESS_TOKEN_EXPIRE_MINUTES, pwd_context
from server.bot_engine import MT5Trader
from server.db_models import load_config, save_config
from server.watchdog import start_watchdog
from server.symbols_router import router as symbols_router
from server.strategies_router import router as strategies_router
from server.history_router import router as history_router
from server.notifications_router import router as notifications_router

from server.schemas import UserConfigSchema, BotStatus, TradeInfo, StatsResponse, ControlRequest, OpenPosition, CloseTradeRequest

# Setup Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("API")

app = FastAPI(
    title="XM Trading Bot",
    swagger_ui_init_oauth={
        "clientId": "swagger",
        "usePkceWithAuthorizationCodeGrant": True,
    }
)

# Global trader instance (used by startup/shutdown events and endpoints)
trader = MT5Trader()

# CORS - Allow Vercel or Localhost
_cors_origins_raw = os.getenv("CORS_ORIGINS", "*")
_cors_origins = [o.strip() for o in _cors_origins_raw.split(",") if o.strip()] if _cors_origins_raw else ["*"]
_cors_allow_credentials = os.getenv("CORS_ALLOW_CREDENTIALS", "false").lower() in {"1", "true", "yes"}

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(symbols_router, prefix="/api")
app.include_router(strategies_router, prefix="/api")
app.include_router(history_router, prefix="/api")
app.include_router(notifications_router, prefix="/api")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global Exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error. Check logs for details."},
    )

@app.on_event("startup")
async def startup_event():
    # Auto-start trading loop on backend startup (default behavior)
    try:
        # Default ON. Set AUTO_START_BOT=0/false/no to disable.
        auto_start = os.getenv("AUTO_START_BOT", "1").lower() in {"1", "true", "yes"}
        config = load_config()
        if auto_start:
            if not getattr(config, "is_running", False):
                config.is_running = True
                save_config(config)
                logger.info("AUTO_START_BOT enabled: set is_running=True")

            logger.info("Auto-starting bot...")
            trader.start()
            start_watchdog(trader)
    except Exception as e:
        logger.error(f"Startup Error: {e}")

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("FastAPI shutdown: stopping bot and watchdog...")
    trader.stop()
    from server.watchdog import _watchdog
    if _watchdog:
        _watchdog.stop()

@app.get("/health")
async def health_check():
    """Check if API is reachable and MT5 connection status."""
    mt5_status = False
    try:
        if mt5 is not None:
            mt5_status = mt5.terminal_info() is not None
    except:
        pass
    return {
        "status": "ok",
        "mt5_connected": mt5_status,
        "bot_running": trader._thread.is_alive() if trader._thread else False
    }

@app.get("/symbols")
async def get_symbols_legacy(email: str = Depends(verify_token)):
    """Get all tradable symbols (legacy endpoint - use /api/symbols instead)."""
    try:
        # If bot not running/connected, we might need to temp connect or return empty
        # trader.get_all_symbols handles check
        syms = trader.get_all_symbols()
        return {"symbols": syms, "count": len(syms)}
    except Exception as e:
        logger.error(f"Error fetching symbols: {e}")
        return {"symbols": [], "count": 0}

# --- Auth ---
@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == form_data.username).first()
        if not user or not pwd_context.verify(form_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        access_token = create_access_token(data={"sub": user.email})
        return {"access_token": access_token, "token_type": "bearer"}
    finally:
        db.close()

@app.post("/control")
async def control_bot(req: ControlRequest, email: str = Depends(verify_token)):
    if req.action == "start":
        trader.start()
        config = load_config()
        config.is_running = True
        save_config(config)
        logger.info(f"Bot started by {email}")
    elif req.action == "stop":
        trader.stop()
        config = load_config()
        config.is_running = False
        save_config(config)
        logger.info(f"Bot stopped by {email}")
    return {"status": "success", "action": req.action}


@app.get("/stats", response_model=StatsResponse)
async def get_stats(email: str = Depends(verify_token)):
    status = trader.get_status()
    balance = 0.0
    equity = 0.0
    
    # Try to fetch live data if connected
    if mt5 is not None and (status['running'] or mt5.terminal_info()):
        try:
            account = mt5.account_info()
            if account:
                balance = account.balance
                equity = account.equity
            
            # Sync Deals to DB
            now = datetime.now()
            start_day = datetime(now.year, now.month, now.day)
            deals = mt5.history_deals_get(start_day, now)
            
            if deals:
                for d in deals:
                    if d.entry == mt5.DEAL_ENTRY_OUT: # Closed trades
                        sync_trade_db(
                            ticket=d.ticket,
                            symbol=d.symbol,
                            type_t="BUY" if d.type == mt5.ORDER_TYPE_BUY else "SELL",
                            price=d.price,
                            profit=d.profit,
                            time_t=datetime.fromtimestamp(d.time),
                            strategy=d.comment if d.comment and d.comment != "FastAPI Bot" else None,
                            volume=d.volume,
                            comment=d.comment
                        )
            
        except Exception as e:
            logger.error(f"Error fetching/syncing stats: {e}")
            
    # Always fetch history from DB (Source of Truth)
    try:
        history_data = get_recent_trades_db(limit=50)
        history = [
            TradeInfo(
                symbol=h["symbol"],
                profit=h["profit"],
                type=h["type"],
                time=h["time"]
            ) for h in history_data
        ]
    except Exception as e:
        logger.error(f"DB Read Error: {e}")
        history = []

    # Get Open Positions
    open_positions = []
    if status['running'] or mt5.terminal_info():
        try:
            positions = mt5.positions_get()
            if positions:
                for p in positions:
                    open_positions.append(OpenPosition(
                        ticket=p.ticket,
                        symbol=p.symbol,
                        type="BUY" if p.type == mt5.ORDER_TYPE_BUY else "SELL",
                        volume=p.volume,
                        profit=p.profit,
                        price=p.price_open,
                        sl=p.sl,
                        tp=p.tp
                    ))
        except Exception as e:
            logger.error(f"Error fetching positions: {e}")

    return StatsResponse(
        **status,
        balance=balance,
        equity=equity,
        history=history,
        open_positions=open_positions
    )

@app.post("/trade/close")
async def close_trade_endpoint(req: CloseTradeRequest, email: str = Depends(verify_token)):
    success, msg = trader.close_trade_by_ticket(req.ticket)
    if success:
         return {"status": "success", "message": msg}
    else:
         raise HTTPException(status_code=400, detail=msg)

@app.post("/trade/close-all")
async def close_all_trades(email: str = Depends(verify_token)):
    """Close all open positions"""
    try:
        import MetaTrader5 as mt5
        positions = mt5.positions_get()
        if not positions:
            return {"status": "success", "message": "No open positions to close", "closed_count": 0}

        closed_count = 0
        errors = []

        for position in positions:
            success, msg = trader.close_trade_by_ticket(position.ticket)
            if success:
                closed_count += 1
            else:
                errors.append(f"Ticket {position.ticket}: {msg}")

        message = f"Closed {closed_count} positions"
        if errors:
            message += f". Errors: {'; '.join(errors)}"

        return {
            "status": "success",
            "message": message,
            "closed_count": closed_count,
            "errors": errors
        }
    except Exception as e:
        logger.error(f"Error closing all trades: {e}")
        raise HTTPException(status_code=500, detail=f"Error closing all trades: {e}")

@app.post("/trade/modify/{ticket}")
async def modify_trade(ticket: int, sl: float = None, tp: float = None, email: str = Depends(verify_token)):
    """Modify stop loss and take profit for a position"""
    try:
        import MetaTrader5 as mt5

        # Get current position
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            raise HTTPException(status_code=404, detail=f"Position {ticket} not found")

        position = positions[0]

        # Prepare modify request
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
            "sl": sl if sl is not None else position.sl,
            "tp": tp if tp is not None else position.tp,
        }

        # Send modify request
        result = mt5.order_send(request)

        if result.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info(f"Position {ticket} modified by {email}: SL={sl}, TP={tp}")
            return {
                "status": "success",
                "message": f"Position {ticket} modified successfully",
                "ticket": ticket,
                "sl": sl,
                "tp": tp
            }
        else:
            error_msg = f"Modify failed: {result.comment}"
            logger.error(error_msg)
            raise HTTPException(status_code=400, detail=error_msg)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error modifying trade {ticket}: {e}")
        raise HTTPException(status_code=500, detail=f"Error modifying trade: {e}")

@app.get("/api/trades")
async def get_trades_api(email: str = Depends(verify_token)):
    """Alias endpoint for dashboard trades page."""
    try:
        positions = mt5.positions_get()
        trades = []
        if positions:
            for p in positions:
                trades.append({
                    "ticket": p.ticket,
                    "symbol": p.symbol,
                    "type": "buy" if p.type == mt5.ORDER_TYPE_BUY else "sell",
                    "volume": p.volume,
                    "price": p.price_open,
                    "sl": p.sl,
                    "tp": p.tp,
                    "profit": p.profit,
                    "comment": getattr(p, "comment", ""),
                    "time": datetime.fromtimestamp(p.time).isoformat() if getattr(p, "time", None) else None
                })
        return {"trades": trades}
    except Exception as e:
        logger.error(f"Error fetching /api/trades: {e}")
        raise HTTPException(status_code=500, detail=f"Error fetching trades: {e}")

@app.post("/api/trades/{ticket}/close")
async def close_trade_api(ticket: int, email: str = Depends(verify_token)):
    return await close_trade_endpoint(CloseTradeRequest(ticket=ticket), email)

@app.post("/api/trades/close-all")
async def close_all_trades_api(email: str = Depends(verify_token)):
    return await close_all_trades(email)

@app.post("/api/trades/{ticket}/modify")
async def modify_trade_api(
    ticket: int,
    payload: dict = Body(default={}),
    email: str = Depends(verify_token)
):
    return await modify_trade(
        ticket=ticket,
        sl=payload.get("sl"),
        tp=payload.get("tp"),
        email=email
    )

@app.post("/emergency-stop")
async def emergency_stop(email: str = Depends(verify_token)):
    """Emergency stop - close all positions and disable trading"""
    try:
        # Close all positions
        import MetaTrader5 as mt5
        positions = mt5.positions_get()
        closed_count = 0

        if positions:
            for position in positions:
                success, msg = trader.close_trade_by_ticket(position.ticket)
                if success:
                    closed_count += 1

        # Stop the bot
        trader.stop()

        # Update config to disable trading
        config = load_config()
        config.is_running = False
        save_config(config)

        logger.warning(f"Emergency stop activated by {email}. Closed {closed_count} positions.")
        return {
            "status": "emergency_stop_activated",
            "message": f"Emergency stop activated. Closed {closed_count} positions and stopped trading.",
            "closed_positions": closed_count
        }
    except Exception as e:
        logger.error(f"Error in emergency stop: {e}")
        raise HTTPException(status_code=500, detail=f"Error in emergency stop: {e}")

@app.post("/api/emergency-stop")
async def emergency_stop_api(email: str = Depends(verify_token)):
    return await emergency_stop(email)

@app.get("/risk/status")
async def get_risk_status(email: str = Depends(verify_token)):
    """Get current risk management status"""
    try:
        config = load_config()
        import MetaTrader5 as mt5

        account_info = mt5.account_info()
        if not account_info:
            return {
                "daily_loss_limit": config.daily_loss_limit,
                "current_pnl": 0.0,
                "margin_level": 0.0,
                "equity": 0.0,
                "balance": 0.0,
                "risk_status": "unknown"
            }

        current_pnl = account_info.equity - account_info.balance
        margin_level = (account_info.equity / account_info.margin) * 100 if account_info.margin > 0 else 0

        # Determine risk status
        risk_status = "normal"
        if current_pnl < -config.daily_loss_limit:
            risk_status = "limit_exceeded"
        elif current_pnl < -config.daily_loss_limit * 0.8:
            risk_status = "warning"
        elif margin_level < 200:  # Less than 200% margin level
            risk_status = "margin_warning"

        return {
            "daily_loss_limit": config.daily_loss_limit,
            "current_pnl": current_pnl,
            "margin_level": margin_level,
            "equity": account_info.equity,
            "balance": account_info.balance,
            "margin": account_info.margin,
            "risk_status": risk_status,
            "open_positions": len(mt5.positions_get()) if mt5.positions_get() else 0
        }
    except Exception as e:
        logger.error(f"Error getting risk status: {e}")
        return {
            "daily_loss_limit": 100.0,
            "current_pnl": 0.0,
            "margin_level": 0.0,
            "equity": 0.0,
            "balance": 0.0,
            "margin": 0.0,
            "risk_status": "error",
            "error": str(e)
        }

@app.get("/api/risk-status")
async def get_risk_status_api(email: str = Depends(verify_token)):
    """Alias endpoint returning the frontend's expected nested shape."""
    base = await get_risk_status(email)

    current_pnl = float(base.get("current_pnl", 0.0))
    daily_limit = float(base.get("daily_loss_limit", 0.0))
    margin_level = float(base.get("margin_level", 0.0))

    if current_pnl < -daily_limit:
        risk_level = "critical"
    elif current_pnl < -(daily_limit * 0.8):
        risk_level = "high"
    elif margin_level > 0 and margin_level < 200:
        risk_level = "medium"
    else:
        risk_level = "low"

    return {
        "risk_status": {
            "daily_loss": abs(min(0.0, current_pnl)),
            "daily_loss_limit": daily_limit,
            "total_open_positions": int(base.get("open_positions", 0)),
            "total_margin_used": float(base.get("margin", 0.0)),
            "account_balance": float(base.get("balance", 0.0)),
            "account_equity": float(base.get("equity", 0.0)),
            "risk_level": risk_level,
        }
    }

# --- Config ---
@app.get("/config", response_model=UserConfigSchema)
async def get_config(email: str = Depends(verify_token)):
    c = load_config()
    return UserConfigSchema(**c.dict())


def _load_reports_strategy_params() -> dict:
    """Load best strategy params from reports/startegy.json (if present)."""
    try:
        project_root = Path(__file__).resolve().parents[1]
        params_file = project_root / "reports" / "startegy.json"
        if not params_file.exists():
            return {}
        with open(params_file, "r") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception as e:
        logger.error(f"Failed to load reports strategy params: {e}")
        return {}


def _get_reports_entry(all_params: dict, symbol: str):
    """Find matching entry in startegy.json for a symbol, handling broker suffixes."""
    if not isinstance(all_params, dict) or not symbol:
        return None

    # Direct key first
    if symbol in all_params:
        return all_params[symbol]

    # Try stripping common suffixes
    candidates = [symbol, symbol.replace('#', '')]
    for suffix in ["m", "+", ".pro", "_i", "c"]:
        if symbol.endswith(suffix):
            candidates.append(symbol[: -len(suffix)])

    for c in candidates:
        if c in all_params:
            return all_params[c]
    return None


@app.get("/api/strategy/active")
async def get_active_strategy_details(email: str = Depends(verify_token)):
    """Return active strategy name, enabled symbols, and effective merged params per symbol."""
    config = load_config()
    all_params = _load_reports_strategy_params()

    symbols = list(config.symbols_enabled or [])
    strategy_params = config.strategy_params or {}

    # Global overrides are scalar keys at the root (non-dict values)
    global_overrides = {
        k: v for k, v in strategy_params.items() if not isinstance(v, dict)
    }

    merged = {}
    for s in symbols:
        # Base: reports params
        reports_entry = _get_reports_entry(all_params, s)
        base_params = {}
        base_tf = None
        if isinstance(reports_entry, dict):
            base_tf = reports_entry.get("best_timeframe")
            base_params = reports_entry.get("params") if isinstance(reports_entry.get("params"), dict) else {}

        # Apply global overrides
        eff_params = {**base_params, **global_overrides}

        # Apply per-symbol overrides if present (exact key)
        per_symbol = strategy_params.get(s)
        if isinstance(per_symbol, dict):
            eff_params.update(per_symbol)

        # Timeframe override: allow global 'timeframe'
        eff_tf = base_tf
        if isinstance(strategy_params.get("timeframe"), str):
            eff_tf = strategy_params.get("timeframe")

        merged[s] = {
            "timeframe": eff_tf,
            "params": eff_params,
            "reports_timeframe": base_tf,
            "reports_params": base_params,
            "global_overrides": global_overrides,
            "symbol_overrides": per_symbol if isinstance(per_symbol, dict) else {},
        }

    return {
        "active_strategy_name": getattr(config, "active_strategy_name", None),
        "is_running": bool(getattr(config, "is_running", False)),
        "symbols_enabled": symbols,
        "effective": merged,
    }

@app.post("/config")
async def update_config(config: UserConfigSchema, email: str = Depends(verify_token)):
    # Basic validation guardrails for strategy_params to avoid silently breaking the trader
    try:
        import json as _json

        def _is_safe_value(v, depth: int = 0) -> bool:
            if depth > 6:
                return False
            if v is None:
                return True
            if isinstance(v, (str, int, float, bool)):
                return True
            if isinstance(v, list):
                return all(_is_safe_value(i, depth + 1) for i in v)
            if isinstance(v, dict):
                return all(
                    isinstance(k, str) and _is_safe_value(val, depth + 1)
                    for k, val in v.items()
                )
            return False

        if not isinstance(config.strategy_params, dict):
            raise ValueError("strategy_params must be an object")
        if len(config.strategy_params) > 500:
            raise ValueError("strategy_params too large")
        if not _is_safe_value(config.strategy_params):
            raise ValueError("strategy_params contains unsupported value types")
        # Ensure JSON-serializable
        _json.dumps(config.strategy_params)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid strategy_params: {e}")

    # Convert schema to internal model
    internal_conf = UserConfig(**config.dict())
    save_config(internal_conf)
    logger.info(f"Config updated by {email}")
    return {"status": "updated"}

if __name__ == "__main__":
    import uvicorn
    # In development, use reload=True
    uvicorn.run("server.app:app", host="0.0.0.0", port=8000, reload=True)
