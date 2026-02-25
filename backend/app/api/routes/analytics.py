from fastapi import APIRouter

router = APIRouter()


@router.get("/reflection-summary")
async def get_reflection_summary():
    """Get RL reflection stats - mistake categories, win rate, lessons."""
    return {
        "total_reflections": 0,
        "win_rate": 0.0,
        "top_mistake_category": "NONE",
        "mistake_distribution": {},
        "recent_lessons": [],
    }


@router.get("/pnl-by-strategy")
async def get_pnl_by_strategy():
    """PnL breakdown by strategy."""
    return []


@router.get("/pnl-by-symbol")
async def get_pnl_by_symbol():
    """PnL breakdown by stock symbol."""
    return []
