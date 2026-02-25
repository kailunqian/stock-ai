from fastapi import APIRouter, BackgroundTasks
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class BacktestRequest(BaseModel):
    symbol: str
    start_date: str = "2024-01-01"
    end_date: str = "2024-12-31"
    initial_capital: float = 100000.0


@router.post("/run")
async def run_backtest(req: BacktestRequest, background_tasks: BackgroundTasks):
    """Run a backtest in the background and return job ID."""
    import uuid
    job_id = str(uuid.uuid4())[:8]

    def _run():
        from ml.backtesting.backtest_engine import BacktestEngine
        engine = BacktestEngine(initial_capital=req.initial_capital)
        result = engine.run(req.symbol, req.start_date, req.end_date)
        # TODO: save result to DB/cache
        return result

    background_tasks.add_task(_run)
    return {"job_id": job_id, "status": "running", "message": f"Backtest started for {req.symbol}"}


@router.post("/run-portfolio")
async def run_portfolio_backtest(
    start_date: str = "2024-01-01",
    end_date: str = "2024-12-31",
):
    """Run backtest on full HK stock universe."""
    from ml.backtesting.backtest_engine import BacktestEngine
    from data.collectors.hk_data_collector import HK_UNIVERSE
    engine = BacktestEngine()
    result = engine.run_portfolio_backtest(
        symbols=list(HK_UNIVERSE.keys()),
        start_date=start_date,
        end_date=end_date,
    )
    return {
        "portfolio_avg_return_pct": result["portfolio_avg_return_pct"],
        "best_stock": result["best_stock"],
        "worst_stock": result["worst_stock"],
        "num_stocks": len(result["individual"]),
    }
