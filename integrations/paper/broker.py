"""Deterministic paper fills. No imports or calls to a real broker."""

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any

from backend.brokers.base import OrderIntent, OrderResult
from core.risk.orders import validate_order


class PaperBroker:
    name = "paper"

    def __init__(self, balance: float = 10000, state: dict[str, Any] | None = None) -> None:
        self.state: dict[str, Any] = (
            state
            if state is not None
            else {
                "balance": balance,
                "positions": {},
                "history": [],
                "requests": {},
                "quotes": {},
            }
        )

    def symbols(self) -> list[str]:
        return ["EURUSD", "GBPUSD", "USDJPY", "BTCUSD#", "ETHUSD#"]

    def account_id(self) -> str:
        return "paper"

    def metadata(self, symbol: str) -> dict[str, float | int]:
        digits = (
            2 if symbol.startswith(("BTC", "ETH", "GOLD", "XAU")) else (3 if "JPY" in symbol else 5)
        )
        point = 10**-digits
        return {
            "volume_min": 0.01,
            "volume_max": 100.0,
            "volume_step": 0.01,
            "tick_size": point,
            "tick_value": point,
            "contract_size": self.contract_size(symbol),
            "digits": digits,
            "point": point,
        }

    def symbol_info(self, symbol: str) -> dict[str, float | int]:
        return self.metadata(symbol)

    def place(self, intent: OrderIntent) -> OrderResult:
        return self.submit(intent)

    def quote(self, symbol: str, *, bid: float, ask: float) -> None:
        if bid <= 0 or ask < bid:
            raise ValueError("Invalid paper quote")
        self.state["quotes"][symbol] = {"bid": bid, "ask": ask}
        for position in list(self.positions()):
            if position["symbol"] != symbol:
                continue
            price = bid if position["type"] == "BUY" else ask
            buy = position["type"] == "BUY"
            stop = price <= position["sl"] if buy else price >= position["sl"]
            target = price >= position["tp"] if buy else price <= position["tp"]
            if stop or target:
                self.close(str(position["ticket"]))

    def submit(self, intent: OrderIntent) -> OrderResult:
        signature = {key: str(value) for key, value in asdict(intent).items()}
        previous = self.state["requests"].get(intent.request_id)
        if previous:
            if previous["signature"] != signature:
                raise ValueError("Request identifier already describes another order")
            return OrderResult(**previous["result"])
        quote = self.state["quotes"].get(intent.symbol)
        result = OrderResult(intent.request_id, "rejected")
        if quote:
            # ponytail: no resting order book here; a nonzero intent.price fills
            # immediately at that price instead of waiting to be touched.
            price = float(intent.price) or (
                quote["ask"] if intent.action == "BUY" else quote["bid"]
            )
            validate_order(
                intent.action,
                price,
                float(intent.stop_loss),
                float(intent.take_profit),
                float(intent.volume),
                0.01,
                100,
                0.01,
            )
            ticket = str(len(self.state["requests"]) + 1)
            self.state["positions"][ticket] = {
                "ticket": int(ticket),
                "symbol": intent.symbol,
                "type": intent.action,
                "volume": float(intent.volume),
                "price": price,
                "open_price": price,
                "sl": float(intent.stop_loss),
                "tp": float(intent.take_profit),
                "profit": 0.0,
                "strategy": intent.strategy_id,
                "time": datetime.now(UTC).isoformat(),
            }
            result = OrderResult(intent.request_id, "accepted", ticket)
        self.state["requests"][intent.request_id] = {
            "signature": signature,
            "result": asdict(result),
        }
        return result

    def reconcile(self, request_id: str) -> OrderResult:
        record = self.state["requests"].get(request_id)
        return OrderResult(**record["result"]) if record else OrderResult(request_id, "unknown")

    def positions(self) -> list[dict[str, Any]]:
        for position in self.state["positions"].values():
            quote = self.state["quotes"][position["symbol"]]
            price = quote["bid"] if position["type"] == "BUY" else quote["ask"]
            direction = 1 if position["type"] == "BUY" else -1
            multiplier = self.contract_size(position["symbol"])
            position["profit"] = (
                (price - position["price"]) * direction * position["volume"] * multiplier
            )
            if "JPY" in position["symbol"]:
                position["profit"] /= price
        return list(self.state["positions"].values())

    @staticmethod
    def contract_size(symbol: str) -> float:
        return 1 if symbol.startswith(("BTC", "ETH")) else 100000

    def close(self, ticket: str) -> OrderResult:
        self.positions()
        position = self.state["positions"].pop(str(ticket), None)
        if position is None:
            return OrderResult(str(ticket), "rejected")
        quote = self.state["quotes"][position["symbol"]]
        position["close_price"] = quote["bid"] if position["type"] == "BUY" else quote["ask"]
        position["close_time"] = datetime.now(UTC).isoformat()
        self.state["balance"] += position["profit"]
        self.state["history"].append(position)
        return OrderResult(str(ticket), "accepted", str(ticket))

    def modify(self, ticket: str, sl: float | None, tp: float | None) -> OrderResult:
        position = self.state["positions"].get(str(ticket))
        if position is None:
            return OrderResult(str(ticket), "rejected")
        quote = self.state["quotes"][position["symbol"]]
        price = quote["bid"] if position["type"] == "BUY" else quote["ask"]
        sl = position["sl"] if sl is None else sl
        tp = position["tp"] if tp is None else tp
        validate_order(position["type"], price, sl, tp, position["volume"], 0.01, 100, 0.01)
        position.update(sl=sl, tp=tp)
        return OrderResult(str(ticket), "accepted", str(ticket))

    def history(self) -> list[dict[str, Any]]:
        return self.state["history"]

    def account(self) -> dict[str, float]:
        unrealized = sum(position["profit"] for position in self.positions())
        balance = float(self.state["balance"])
        return {"balance": balance, "equity": balance + unrealized, "margin_level": 0.0}

    def quotes(self, symbols: list[str]) -> list[dict[str, Any]]:
        refs, items = self.state.get("day_references", {}), []
        for symbol in symbols[:50]:
            q = self.state["quotes"].get(symbol)
            if not q:
                items.append({"symbol": symbol, "available": False})
                continue
            bid, ask = float(q["bid"]), float(q["ask"])
            digits = (
                2
                if symbol.startswith(("BTC", "ETH", "GOLD", "XAU"))
                else (3 if "JPY" in symbol else 5)
            )
            ref = float(refs.get(symbol, bid) or bid)
            change = round(bid - ref, digits)
            items.append(
                {
                    "symbol": symbol,
                    "broker_symbol": symbol,
                    "available": True,
                    "bid": bid,
                    "ask": ask,
                    "price": bid,
                    "digits": digits,
                    "spread": round(max(0.0, ask - bid), digits),
                    "description": symbol,
                    "day_open": ref,
                    "prev_close": ref,
                    "change": change,
                    "change_percent": round((change / ref) * 100, 4) if ref else 0.0,
                    "server_time": int(datetime.now(UTC).timestamp()),
                }
            )
        return items
