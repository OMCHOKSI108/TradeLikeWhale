
from pydantic import BaseModel, Field
from typing import List, Optional, Literal, Any

class UserConfigSchema(BaseModel):
    daily_loss_limit: float = Field(100.0, ge=0)
    symbols_enabled: List[str] = ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]
    strategy_params: dict = {}
    is_running: bool = False

class BotStatus(BaseModel):
    running: bool
    daily_pnl: float
    active_trades: int
    last_error: Optional[str] = None

class TradeInfo(BaseModel):
    symbol: str
    profit: float
    type: str # BUY/SELL
    time: str

class OpenPosition(BaseModel):
    ticket: int
    symbol: str
    type: str 
    volume: float
    profit: float
    price: float
    sl: float
    tp: float

class StatsResponse(BotStatus):
    balance: float = 0.0
    equity: float = 0.0
    history: List[TradeInfo] = []
    open_positions: List[OpenPosition] = []

class CloseTradeRequest(BaseModel):
    ticket: int

class ControlRequest(BaseModel):
    action: Literal["start", "stop"]

class LoginRequest(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
