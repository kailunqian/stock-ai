from fastapi import APIRouter, Query
from typing import Optional

router = APIRouter()


@router.get("/scan")
async def scan_signals(
    symbols: Optional[str] = Query(None, description="Comma-separated symbols, e.g. 00700.HK,09988.HK"),
    min_confidence: float = Query(0.62, ge=0.0, le=1.0),
):
    """Scan universe for current trade signals."""
    from data.collectors.hk_data_collector import HKDataCollector, HK_UNIVERSE
    from ml.strategies.strategy_ensemble import StrategyEnsemble

    collector = HKDataCollector()
    ensemble = StrategyEnsemble()

    sym_list = symbols.split(",") if symbols else list(HK_UNIVERSE.keys())[:10]
    market_data = collector.get_batch(sym_list, period="3mo", interval="1d")
    raw_signals = ensemble.scan_universe(market_data)

    return [
        {
            "symbol": s.symbol,
            "direction": s.direction,
            "entry_price": s.entry_price,
            "stop_loss": s.stop_loss,
            "take_profit": s.take_profit,
            "expected_return_pct": s.expected_return_pct,
            "expected_profit_hkd": s.expected_profit_hkd,
            "confidence": s.confidence,
            "strategy": s.strategy_name,
            "reason": s.reason,
            "steps": s.steps,
        }
        for s in raw_signals
        if s.confidence >= min_confidence
    ]


@router.get("/quote/{symbol}")
async def get_quote(symbol: str):
    """Get real-time quote for a symbol."""
    from data.collectors.hk_data_collector import HKDataCollector
    collector = HKDataCollector()
    return collector.get_realtime_quote(symbol)
