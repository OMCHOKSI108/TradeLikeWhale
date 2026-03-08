
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, BigInteger, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
import os
from datetime import datetime
from dotenv import load_dotenv
import json
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from pathlib import Path

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    project_root = Path(__file__).resolve().parents[1]
    data_dir = project_root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    db_path = (data_dir / "local_trades.db").resolve()
    # Use absolute path to avoid cwd-dependent failures (Windows/uvicorn reload)
    DATABASE_URL = f"sqlite:///{db_path.as_posix()}"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- Models ---

class Trade(Base):
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True, index=True)
    ticket = Column(BigInteger, unique=True, index=True) # MT5 Deal Ticket
    symbol = Column(String, index=True)
    type = Column(String) # BUY/SELL
    volume = Column(Float)
    open_price = Column(Float)
    close_price = Column(Float, nullable=True)
    sl = Column(Float, nullable=True)
    tp = Column(Float, nullable=True)
    open_time = Column(DateTime, default=datetime.utcnow)
    close_time = Column(DateTime, nullable=True)
    profit = Column(Float, default=0.0)
    commission = Column(Float, default=0.0)
    swap = Column(Float, default=0.0)
    strategy = Column(String, nullable=True)
    comment = Column(Text, nullable=True)
    status = Column(String, default="open") # open, closed
    time = Column(DateTime, default=datetime.utcnow) # For backward compatibility
    price = Column(Float) # For backward compatibility

class TradeHistory(Base):
    __tablename__ = "trade_history"
    id = Column(Integer, primary_key=True, index=True)
    ticket = Column(BigInteger, index=True)
    symbol = Column(String, index=True)
    type = Column(String) # BUY/SELL
    volume = Column(Float)
    open_price = Column(Float)
    close_price = Column(Float)
    sl = Column(Float, nullable=True)
    tp = Column(Float, nullable=True)
    open_time = Column(DateTime)
    close_time = Column(DateTime)
    profit = Column(Float)
    commission = Column(Float, default=0.0)
    swap = Column(Float, default=0.0)
    strategy = Column(String, nullable=True)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    type = Column(String, index=True) # trade_opened, trade_closed, sl_hit, tp_hit, daily_loss, strategy_change, connection_lost
    title = Column(String)
    message = Column(Text)
    level = Column(String, default="info") # info, warning, error, success
    trade_ticket = Column(BigInteger, nullable=True)
    symbol = Column(String, nullable=True)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_email = Column(String, nullable=True)

class PerformanceMetric(Base):
    __tablename__ = "performance_metrics"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, index=True)
    symbol = Column(String, nullable=True)
    strategy = Column(String, nullable=True)
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    total_profit = Column(Float, default=0.0)
    win_rate = Column(Float, default=0.0)
    profit_factor = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, default=0.0)
    expectancy = Column(Float, default=0.0)
    avg_trade_duration = Column(Float, default=0.0) # in hours
    created_at = Column(DateTime, default=datetime.utcnow)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)

class AppConfig(Base):
    __tablename__ = "config"
    id = Column(Integer, primary_key=True)
    is_running = Column(Boolean, default=False)
    daily_loss_limit = Column(Float, default=50.0)
    daily_sl_enabled = Column(Boolean, default=True) # New: Toggle for Daily SL
    lot_size = Column(Float, default=0.01)           # New: Global Lot Size
    active_strategy_name = Column(String, default="Technical_Ensemble")
    symbols_enabled_str = Column(String, default="EURUSD,GBPUSD,USDJPY,BTCUSD#,ETHUSD#") 
    strategy_params_str = Column(String, default="{}")


def init_db():
    """Ensure DB schema exists (safe to call multiple times)."""
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as e:
        # Do not crash import; callers will surface DB errors if any
        print(f"DB Init Error: {e}")

class UserConfig(BaseModel):
    daily_loss_limit: float
    symbols_enabled: List[str]
    strategy_params: Dict[str, Any]
    is_running: bool
    daily_sl_enabled: bool = True
    lot_size: float = 0.01
    active_strategy_name: Optional[str] = None

# --- Helpers ---

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def load_config() -> UserConfig:
    init_db()
    db = SessionLocal()
    try:
        config = db.query(AppConfig).filter(AppConfig.id == 1).first()
        if not config:
            config = AppConfig(id=1)
            db.add(config)
            db.commit()
            db.refresh(config)
        
        try:
            strat_params = json.loads(config.strategy_params_str)
        except:
            strat_params = {}

        return UserConfig(
            daily_loss_limit=config.daily_loss_limit,
            symbols_enabled=config.symbols_enabled_str.split(",") if config.symbols_enabled_str else [],
            strategy_params=strat_params,
            is_running=config.is_running,
            daily_sl_enabled=config.daily_sl_enabled,
            lot_size=config.lot_size,
            active_strategy_name=config.active_strategy_name
        )
    finally:
        db.close()

def save_config(new_conf: UserConfig):
    init_db()
    db = SessionLocal()
    try:
        config = db.query(AppConfig).filter(AppConfig.id == 1).first()
        if not config:
            config = AppConfig(id=1)
            db.add(config)
        
        config.daily_loss_limit = new_conf.daily_loss_limit
        config.symbols_enabled_str = ",".join(new_conf.symbols_enabled)
        config.strategy_params_str = json.dumps(new_conf.strategy_params)
        config.is_running = new_conf.is_running
        config.daily_sl_enabled = new_conf.daily_sl_enabled
        config.lot_size = new_conf.lot_size
        config.active_strategy_name = new_conf.active_strategy_name
        db.commit()
    finally:
        db.close()

def sync_trade_db(ticket: int, symbol: str, type_t: str, price: float, profit: float, time_t: datetime,
                   strategy: str = None, volume: float = 0.01, comment: str = None,
                   open_price: float = None, open_time: datetime = None,
                   sl: float = None, tp: float = None,
                   commission: float = 0.0, swap: float = 0.0):
    db = SessionLocal()
    try:
        # 1. Update/Insert 'Trade' (Legacy/Dashboard Widgets)
        exists = db.query(Trade).filter(Trade.ticket == ticket).first()
        if not exists:
            t = Trade(
                ticket=ticket, symbol=symbol, type=type_t, price=price, 
                profit=profit, time=time_t, strategy=strategy,
                volume=volume, comment=comment, status="closed",
                open_price=open_price or 0.0,
                close_price=price,
                open_time=open_time or time_t,
                close_time=time_t,
                sl=sl or 0.0, tp=tp or 0.0,
                commission=commission, swap=swap
            )
            db.add(t)
        else:
            # Update existing if needed
            exists.profit = profit
            exists.status = "closed"
            exists.close_time = time_t
            exists.close_price = price
            if open_price and exists.open_price in (None, 0.0):
                exists.open_price = open_price
            if open_time and exists.open_time == exists.close_time:
                exists.open_time = open_time
            if sl:
                exists.sl = sl
            if tp:
                exists.tp = tp
            exists.commission = commission
            exists.swap = swap
        
        # 2. Update/Insert 'TradeHistory' (For History Page)
        h_exists = db.query(TradeHistory).filter(TradeHistory.ticket == ticket).first()
        if not h_exists:
            h = TradeHistory(
                ticket=ticket,
                symbol=symbol,
                type=type_t,
                volume=volume,
                open_price=open_price or 0.0,
                close_price=price,
                sl=sl or 0.0,
                tp=tp or 0.0,
                profit=profit,
                commission=commission,
                swap=swap,
                open_time=open_time or time_t,
                close_time=time_t,
                strategy=strategy,
                comment=comment
            )
            db.add(h)
        else:
            # Update fields that may have been placeholders
            if open_price and h_exists.open_price in (None, 0.0):
                h_exists.open_price = open_price
            if open_time and h_exists.open_time == h_exists.close_time:
                h_exists.open_time = open_time
            if sl:
                h_exists.sl = sl
            if tp:
                h_exists.tp = tp
            h_exists.commission = commission
            h_exists.swap = swap
            h_exists.profit = profit
        
        db.commit()
    except Exception as e:
        print(f"DB Sync Error: {e}")
    finally:
        db.close()

def get_recent_trades_db(limit=50):
    db = SessionLocal()
    try:
        trades = db.query(Trade).order_by(Trade.time.desc()).limit(limit).all()
        return [
            {
                "time": t.time.strftime("%Y-%m-%d %H:%M:%S"),
                "symbol": t.symbol,
                "type": t.type,
                "profit": t.profit,
                "price": t.price
            }
            for t in trades
        ]
    finally:
        db.close()
