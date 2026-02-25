"""
Strategy Ensemble - selects best strategy based on market regime.
Aggregates signals from all strategies with confidence weighting.
"""
import pandas as pd
from typing import Optional
from loguru import logger
from .strategy_base import TradeSignal
from .momentum import MomentumStrategy
from .mean_reversion import MeanReversionStrategy


def detect_market_regime(df: pd.DataFrame) -> str:
    """
    Classify current market regime:
    - TRENDING_UP: clear uptrend
    - TRENDING_DOWN: clear downtrend
    - RANGING: sideways / choppy
    - HIGH_VOL: high volatility event
    """
    if len(df) < 30 or "SMA_20" not in df.columns:
        return "RANGING"

    close = df["Close"].iloc[-1]
    sma20 = df["SMA_20"].iloc[-1]
    sma50 = df["SMA_50"].iloc[-1] if "SMA_50" in df.columns else sma20
    volatility = df.get("Volatility_20", pd.Series([0.02])).iloc[-1] if "Volatility_20" in df else 0.02
    rsi = df["RSI_14"].iloc[-1] if "RSI_14" in df.columns else 50

    if volatility > 0.04:
        return "HIGH_VOL"

    # ADX-like: measure trend using MA alignment
    ma_aligned_up = close > sma20 > sma50
    ma_aligned_down = close < sma20 < sma50
    ma_spread = abs(sma20 - sma50) / sma50

    if ma_aligned_up and ma_spread > 0.01 and rsi > 55:
        return "TRENDING_UP"
    elif ma_aligned_down and ma_spread > 0.01 and rsi < 45:
        return "TRENDING_DOWN"
    else:
        return "RANGING"


class StrategyEnsemble:
    """
    Combines multiple strategies and selects signals based on regime.
    Returns the highest-confidence signal that meets minimum threshold.
    """

    def __init__(self, capital: float = 100000.0, allow_short: bool = True):
        self.strategies = {
            "momentum": MomentumStrategy(capital, allow_short),
            "mean_reversion": MeanReversionStrategy(capital, allow_short),
        }
        self.min_signal_confidence = 0.62
        self.trade_history: list[dict] = []

        # Regime → best strategy weights
        self.regime_weights = {
            "TRENDING_UP": {"momentum": 1.0, "mean_reversion": 0.3},
            "TRENDING_DOWN": {"momentum": 0.8, "mean_reversion": 0.3},
            "RANGING": {"momentum": 0.3, "mean_reversion": 1.0},
            "HIGH_VOL": {"momentum": 0.2, "mean_reversion": 0.2},  # Avoid trading in high vol
        }

    def analyze(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """
        Run all strategies, weight by regime, return best signal.
        """
        regime = detect_market_regime(df)
        weights = self.regime_weights.get(regime, {})

        logger.debug(f"{symbol} | Regime: {regime}")

        best_signal: Optional[TradeSignal] = None
        best_score = 0.0

        for name, strategy in self.strategies.items():
            try:
                signal = strategy.generate_signal(df, symbol)
                if signal is None:
                    continue
                weight = weights.get(name, 0.5)
                score = signal.confidence * weight

                if score > best_score and signal.confidence >= self.min_signal_confidence:
                    best_score = score
                    best_signal = signal
                    logger.debug(f"  {name}: {signal.direction} conf={signal.confidence:.2f} score={score:.2f}")
            except Exception as e:
                logger.warning(f"Strategy {name} error on {symbol}: {e}")

        if best_signal:
            best_signal.reason = f"[Regime: {regime}] " + best_signal.reason
            logger.info(
                f"SIGNAL | {symbol} | {best_signal.direction} | "
                f"Strategy: {best_signal.strategy_name} | "
                f"Confidence: {best_signal.confidence:.1%} | "
                f"Expected profit: {best_signal.expected_profit_hkd:.0f} HKD"
            )

        return best_signal

    def scan_universe(self, data: dict[str, pd.DataFrame]) -> list[TradeSignal]:
        """Scan all stocks and return ranked signals."""
        signals = []
        for symbol, df in data.items():
            signal = self.analyze(df, symbol)
            if signal:
                signals.append(signal)

        # Rank by expected profit / confidence
        signals.sort(key=lambda s: s.expected_profit_hkd * s.confidence, reverse=True)
        return signals
