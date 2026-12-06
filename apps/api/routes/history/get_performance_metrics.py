import statistics
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from apps.api.auth import verify_token
from apps.api.routes.history.common import logger
from shared.clock import utcnow
from shared.persistence.compat import TradeHistory, get_db

router = APIRouter()


@router.get("/history/performance")
def get_performance_metrics(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
    period: str = Query("30d"),
    symbol: str | None = Query(None),
):
    try:
        now = utcnow()
        if period == "all":
            start_date = datetime.min
        elif period == "7d":
            start_date = now - timedelta(days=7)
        elif period == "30d":
            start_date = now - timedelta(days=30)
        elif period == "90d":
            start_date = now - timedelta(days=90)
        elif period == "1y":
            start_date = now - timedelta(days=365)
        else:
            start_date = now - timedelta(days=30)
        query = db.query(TradeHistory).filter(
            TradeHistory.close_time >= start_date, TradeHistory.close_time <= now
        )
        if symbol:
            query = query.filter(TradeHistory.symbol == symbol)
        trades = query.order_by(TradeHistory.close_time.asc()).all()
        if not trades:
            return {
                "period": period,
                "metrics": {
                    "total_trades": 0,
                    "win_rate": 0,
                    "total_profit": 0,
                    "sharpe_ratio": 0,
                    "max_drawdown": 0,
                    "expectancy": 0,
                    "profit_factor": 0,
                    "avg_trade_duration": 0,
                    "winning_trades": 0,
                    "losing_trades": 0,
                    "total_loss": 0,
                    "net_profit": 0,
                    "average_profit": 0,
                    "average_loss": 0,
                    "max_drawdown_date": "",
                    "consecutive_wins": 0,
                    "consecutive_losses": 0,
                    "largest_win": 0,
                    "largest_loss": 0,
                },
                "equity_curve": [],
                "symbol_breakdown": [],
                "monthly_performance": [],
                "drawdown_periods": [],
            }
        profits = [float(t.profit) for t in trades]
        winning = [t for t in trades if t.profit > 0]
        losing = [t for t in trades if t.profit <= 0]
        total_profit = sum(profits)
        win_rate = len(winning) / len(trades) * 100 if trades else 0
        avg_win = sum(float(t.profit) for t in winning) / len(winning) if winning else 0
        avg_loss = sum(float(t.profit) for t in losing) / len(losing) if losing else 0
        profit_factor = -avg_win / avg_loss if avg_loss < 0 else 0
        expectancy = win_rate / 100 * avg_win + (100 - win_rate) / 100 * avg_loss
        if len(profits) > 1:
            avg_return = statistics.mean(profits)
            std_return = statistics.stdev(profits)
            sharpe_ratio = avg_return / std_return if std_return != 0 else 0
        else:
            sharpe_ratio = 0
        running_total = 10000.0
        peak = running_total
        max_dd = 0.0
        equity_curve = []
        drawdown_periods: list[dict[str, object]] = []
        for t in trades:
            running_total += float(t.profit)
            peak = max(peak, running_total)
            drawdown = (peak - running_total) / peak * 100 if peak > 0 else 0
            max_dd = max(max_dd, drawdown)
            when = t.close_time or t.open_time
            equity_curve.append(
                {
                    "date": when.isoformat() if when else None,
                    "equity": round(running_total, 2),
                    "balance": round(running_total, 2),
                    "drawdown": round(drawdown, 2),
                }
            )
        durations = []
        for t in trades:
            if t.open_time and t.close_time:
                durations.append((t.close_time - t.open_time).total_seconds() / 3600)
        symbol_stats: dict[str, dict[str, float]] = {}
        for t in trades:
            symbol_stats.setdefault(
                t.symbol,
                {"total_trades": 0, "winning_trades": 0, "total_profit": 0.0, "win_rate": 0.0},
            )
            symbol_stats[t.symbol]["total_trades"] += 1
            symbol_stats[t.symbol]["total_profit"] += float(t.profit)
            if t.profit > 0:
                symbol_stats[t.symbol]["winning_trades"] += 1
        symbol_breakdown_list = []
        for symbol, stats in symbol_stats.items():
            stats["win_rate"] = (
                round(stats["winning_trades"] / stats["total_trades"] * 100, 2)
                if stats["total_trades"]
                else 0.0
            )
            stats["total_profit"] = round(stats["total_profit"], 2)
            symbol_breakdown_list.append(
                {
                    "symbol": symbol,
                    "trades": stats["total_trades"],
                    "profit": stats["total_profit"],
                    "win_rate": stats["win_rate"],
                    "profit_factor": 0,
                }
            )
        monthly_performance: list[dict[str, object]] = []
        return {
            "period": period,
            "metrics": {
                "total_trades": len(trades),
                "win_rate": round(win_rate, 2),
                "total_profit": round(total_profit, 2),
                "sharpe_ratio": round(sharpe_ratio, 2),
                "max_drawdown": round(max_dd, 2),
                "expectancy": round(expectancy, 2),
                "profit_factor": round(profit_factor, 2),
                "avg_trade_duration": round(sum(durations) / len(durations), 1) if durations else 0,
                "total_loss": 0,
                "net_profit": round(total_profit, 2),
                "average_profit": round(avg_win, 2),
                "average_loss": round(avg_loss, 2),
                "max_drawdown_date": "",
                "consecutive_wins": 0,
                "consecutive_losses": 0,
                "largest_win": round(max(profits) if profits else 0, 2),
                "largest_loss": round(min(profits) if profits else 0, 2),
                "winning_trades": len(winning),
                "losing_trades": len(losing),
            },
            "equity_curve": equity_curve,
            "symbol_breakdown": symbol_breakdown_list,
            "monthly_performance": monthly_performance,
            "drawdown_periods": drawdown_periods,
        }
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error retrieving performance metrics: {e}"
        ) from e
