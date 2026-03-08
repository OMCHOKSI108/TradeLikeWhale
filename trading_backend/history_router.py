from datetime import datetime, timedelta
import csv
import io
import logging
import math
import statistics
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import and_
from sqlalchemy.orm import Session

from trading_backend.auth import verify_token
from trading_backend.db_models import TradeHistory, get_db

logger = logging.getLogger(__name__)
router = APIRouter()


def _parse_date(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


@router.get("/history/trades")
async def get_trade_history(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500),
    symbol: Optional[str] = Query(None),
    trade_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    min_profit: Optional[float] = Query(None),
    max_profit: Optional[float] = Query(None),
):
    """Paginated trade history with frontend-compatible response shape."""
    try:
        query = db.query(TradeHistory)
        filters = []

        if symbol:
            filters.append(TradeHistory.symbol.ilike(f"%{symbol}%"))
        if trade_type:
            filters.append(TradeHistory.type.ilike(f"%{trade_type}%"))

        start_dt = _parse_date(start_date)
        if start_dt:
            filters.append(TradeHistory.open_time >= start_dt)

        end_dt = _parse_date(end_date)
        if end_dt:
            filters.append(TradeHistory.close_time <= end_dt)

        if min_profit is not None:
            filters.append(TradeHistory.profit >= min_profit)
        if max_profit is not None:
            filters.append(TradeHistory.profit <= max_profit)

        # TradeHistory table stores closed trades; keep status filter for UI compatibility
        if status and status.lower() not in {"all", "closed"}:
            return {
                "trades": [],
                "pagination": {
                    "total": 0,
                    "page": page,
                    "per_page": per_page,
                    "total_pages": 0,
                },
                "filters": {
                    "symbol": symbol,
                    "trade_type": trade_type,
                    "status": status,
                    "start_date": start_date,
                    "end_date": end_date,
                    "min_profit": min_profit,
                    "max_profit": max_profit,
                },
            }

        if filters:
            query = query.filter(and_(*filters))

        total = query.count()
        offset = (page - 1) * per_page
        total_pages = math.ceil(total / per_page) if total else 0

        trades = (
            query.order_by(TradeHistory.close_time.desc())
            .offset(offset)
            .limit(per_page)
            .all()
        )

        trades_data = []
        for t in trades:
            duration_minutes = None
            if t.open_time and t.close_time:
                duration_minutes = max(0, int((t.close_time - t.open_time).total_seconds() // 60))

            trades_data.append(
                {
                    "id": t.id,
                    "ticket": t.ticket,
                    "symbol": t.symbol,
                    "trade_type": (t.type or "unknown").lower(),
                    "volume": t.volume,
                    "open_price": t.open_price,
                    "close_price": t.close_price,
                    "sl": t.sl,
                    "tp": t.tp,
                    "profit": t.profit,
                    "commission": t.commission,
                    "swap": t.swap,
                    "comment": t.comment,
                    "strategy": t.strategy,
                    "open_time": t.open_time.isoformat() if t.open_time else None,
                    "close_time": t.close_time.isoformat() if t.close_time else None,
                    "duration": duration_minutes,
                    "status": "closed",
                }
            )

        return {
            "trades": trades_data,
            "pagination": {
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages,
            },
            "filters": {
                "symbol": symbol,
                "trade_type": trade_type,
                "status": status,
                "start_date": start_date,
                "end_date": end_date,
                "min_profit": min_profit,
                "max_profit": max_profit,
            },
        }
    except Exception as e:
        logger.error(f"Error getting trade history: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving trade history: {e}")


@router.get("/history/performance")
async def get_performance_metrics(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
    period: str = Query("30d"),
):
    try:
        now = datetime.now()
        if period == "7d":
            start_date = now - timedelta(days=7)
        elif period == "30d":
            start_date = now - timedelta(days=30)
        elif period == "90d":
            start_date = now - timedelta(days=90)
        elif period == "1y":
            start_date = now - timedelta(days=365)
        else:
            start_date = now - timedelta(days=30)

        trades = (
            db.query(TradeHistory)
            .filter(TradeHistory.close_time >= start_date, TradeHistory.close_time <= now)
            .order_by(TradeHistory.close_time.asc())
            .all()
        )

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
                },
                "equity_curve": [],
                "symbol_breakdown": [],
                "monthly_performance": [], # Also adding missing field just in case
                "drawdown_periods": [],    # Also adding missing field just in case
            }

        profits = [float(t.profit) for t in trades]
        winning = [t for t in trades if t.profit > 0]
        losing = [t for t in trades if t.profit <= 0]

        total_profit = sum(profits)
        win_rate = (len(winning) / len(trades)) * 100 if trades else 0
        avg_win = sum(float(t.profit) for t in winning) / len(winning) if winning else 0
        avg_loss = sum(float(t.profit) for t in losing) / len(losing) if losing else 0
        profit_factor = (-avg_win / avg_loss) if avg_loss < 0 else 0
        expectancy = (win_rate / 100 * avg_win) + ((100 - win_rate) / 100 * avg_loss)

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
        
        # Drawdown periods logic could be added here but keeping simple for now
        drawdown_periods = [] 

        for t in trades:
            running_total += float(t.profit)
            peak = max(peak, running_total)
            drawdown = ((peak - running_total) / peak * 100) if peak > 0 else 0
            max_dd = max(max_dd, drawdown)
            when = t.close_time or t.open_time
            equity_curve.append(
                {
                    "date": when.isoformat() if when else None,
                    "equity": round(running_total, 2),
                    "balance": round(running_total, 2), # Simplified
                    "drawdown": round(drawdown, 2),
                }
            )

        durations = []
        for t in trades:
            if t.open_time and t.close_time:
                durations.append((t.close_time - t.open_time).total_seconds() / 3600)

        symbol_stats = {}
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
            
            symbol_breakdown_list.append({
                "symbol": symbol,
                "trades": stats["total_trades"],
                "profit": stats["total_profit"],
                "win_rate": stats["win_rate"],
                "profit_factor": 0 # Placeholder as per current logic
            })

        # Monthly performance (simplified)
        monthly_performance = []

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
                "total_loss": 0, # Added for frontend compatibility
                "net_profit": round(total_profit, 2), # Added for frontend
                "average_profit": round(avg_win, 2), # Added
                "average_loss": round(avg_loss, 2), # Added
                "max_drawdown_date": "", # Added
                "consecutive_wins": 0, # Added
                "consecutive_losses": 0, # Added
                "largest_win": round(max(profits) if profits else 0, 2),
                "largest_loss": round(min(profits) if profits else 0, 2),
                "winning_trades": len(winning),
                "losing_trades": len(losing),
            },
            "equity_curve": equity_curve,
            "symbol_breakdown": symbol_breakdown_list,
            "monthly_performance": monthly_performance,
            "drawdown_periods": drawdown_periods
        }
    except Exception as e:
        logger.error(f"Error getting performance metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Error retrieving performance metrics: {e}")


@router.get("/history/export")
@router.get("/history/export/csv")
async def export_trades_csv(
    db: Session = Depends(get_db),
    email: str = Depends(verify_token),
    symbol: Optional[str] = Query(None),
    trade_type: Optional[str] = Query(None),
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    min_profit: Optional[float] = Query(None),
    max_profit: Optional[float] = Query(None),
):
    try:
        query = db.query(TradeHistory)
        filters = []

        if symbol:
            filters.append(TradeHistory.symbol.ilike(f"%{symbol}%"))
        if trade_type:
            filters.append(TradeHistory.type.ilike(f"%{trade_type}%"))

        start_dt = _parse_date(start_date)
        if start_dt:
            filters.append(TradeHistory.open_time >= start_dt)

        end_dt = _parse_date(end_date)
        if end_dt:
            filters.append(TradeHistory.close_time <= end_dt)

        if min_profit is not None:
            filters.append(TradeHistory.profit >= min_profit)
        if max_profit is not None:
            filters.append(TradeHistory.profit <= max_profit)

        if filters:
            query = query.filter(and_(*filters))

        trades = query.order_by(TradeHistory.close_time.desc()).all()

        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=[
                "ticket",
                "symbol",
                "type",
                "volume",
                "open_price",
                "close_price",
                "sl",
                "tp",
                "open_time",
                "close_time",
                "profit",
                "commission",
                "swap",
                "strategy",
                "comment",
            ],
        )
        writer.writeheader()

        for t in trades:
            writer.writerow(
                {
                    "ticket": t.ticket,
                    "symbol": t.symbol,
                    "type": t.type,
                    "volume": t.volume,
                    "open_price": t.open_price,
                    "close_price": t.close_price,
                    "sl": t.sl,
                    "tp": t.tp,
                    "open_time": t.open_time.isoformat() if t.open_time else "",
                    "close_time": t.close_time.isoformat() if t.close_time else "",
                    "profit": t.profit,
                    "commission": t.commission,
                    "swap": t.swap,
                    "strategy": t.strategy,
                    "comment": t.comment,
                }
            )

        content = output.getvalue()
        output.close()
        filename = f"trade_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        return Response(
            content=content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
    except Exception as e:
        logger.error(f"Error exporting trades: {e}")
        raise HTTPException(status_code=500, detail=f"Error exporting trades: {e}")
