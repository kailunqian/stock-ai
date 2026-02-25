from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import date

router = APIRouter()


class TradeHistoryResponse(BaseModel):
    id: int
    symbol: str
    direction: str
    status: str
    entry_price: float
    exit_price: Optional[float]
    quantity: int
    realized_pnl: Optional[float]
    return_pct: Optional[float]
    strategy_name: str
    trade_reason: str
    expected_profit_hkd: float
    entry_time: Optional[str]
    exit_time: Optional[str]
    reflection_notes: Optional[str]
    was_successful: Optional[bool]
    mistake_category: Optional[str]


@router.get("/", response_model=list[TradeHistoryResponse])
async def get_trades(
    limit: int = Query(50, le=500),
    offset: int = Query(0),
    symbol: Optional[str] = None,
    status: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
):
    """Get trade history with optional filters."""
    # TODO: query from DB
    return []


@router.get("/summary")
async def get_trade_summary():
    """Summary stats: total trades, win rate, total PnL."""
    return {
        "total_trades": 0,
        "win_rate": 0.0,
        "total_pnl_hkd": 0.0,
        "avg_trade_pnl_hkd": 0.0,
        "best_trade_hkd": 0.0,
        "worst_trade_hkd": 0.0,
    }


@router.get("/{trade_id}")
async def get_trade(trade_id: int):
    """Get single trade detail with full reflection."""
    return {"trade_id": trade_id}
