from fastapi import APIRouter
from typing import Optional

router = APIRouter()


@router.get("/")
async def get_portfolio():
    """Get current portfolio state."""
    return {
        "total_value_hkd": 0.0,
        "cash_hkd": 0.0,
        "positions_value_hkd": 0.0,
        "unrealized_pnl_hkd": 0.0,
        "realized_pnl_hkd": 0.0,
        "daily_pnl_hkd": 0.0,
        "positions": [],
    }


@router.get("/equity-curve")
async def get_equity_curve(days: int = 30):
    """Get portfolio equity curve for charting."""
    return {"data": [], "period_days": days}


@router.get("/metrics")
async def get_metrics():
    """Get Sharpe, Sortino, max drawdown etc."""
    return {
        "sharpe_ratio": 0.0,
        "sortino_ratio": 0.0,
        "max_drawdown_pct": 0.0,
        "win_rate": 0.0,
        "profit_factor": 0.0,
        "calmar_ratio": 0.0,
    }
