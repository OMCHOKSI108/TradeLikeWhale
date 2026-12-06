from fastapi import APIRouter

from .export_trades_csv import router as export_trades_csv_router
from .get_performance_metrics import router as get_performance_metrics_router
from .get_trade_history import router as get_trade_history_router

router = APIRouter()
router.include_router(get_trade_history_router)
router.include_router(get_performance_metrics_router)
router.include_router(export_trades_csv_router)
