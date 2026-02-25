"""
Momentum Strategy - Buy strength, sell weakness.
Works well in trending HK markets (bull runs, sector rotations).
"""
import pandas as pd
import numpy as np
from typing import Optional
from .strategy_base import BaseStrategy, TradeSignal


class MomentumStrategy(BaseStrategy):
    """
    MACD + RSI momentum breakout strategy.

    Entry conditions (BUY):
    - MACD histogram turns positive (bullish crossover)
    - RSI between 50-70 (not overbought)
    - Price above 20-day SMA
    - Volume above 1.2x average

    Entry conditions (SHORT):
    - MACD histogram turns negative (bearish crossover)
    - RSI between 30-50
    - Price below 20-day SMA
    - Volume above 1.2x average
    """

    def __init__(self, capital: float = 100000.0, allow_short: bool = True):
        super().__init__("Momentum_MACD_RSI", capital)
        self.allow_short = allow_short

    def generate_signal(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        if len(df) < 30:
            return None

        required = ["Close", "MACD_hist", "RSI_14", "SMA_20", "ATR_14", "Volume"]
        if not all(c in df.columns for c in required):
            return None

        close = df["Close"].iloc[-1]
        prev_close = df["Close"].iloc[-2]
        macd_hist = df["MACD_hist"].iloc[-1]
        prev_macd = df["MACD_hist"].iloc[-2]
        rsi = df["RSI_14"].iloc[-1]
        sma20 = df["SMA_20"].iloc[-1]
        avg_volume = df["Volume"].rolling(20).mean().iloc[-1]
        curr_volume = df["Volume"].iloc[-1]
        volume_ratio = curr_volume / avg_volume if avg_volume > 0 else 1.0

        direction = None
        confidence = 0.0

        # --- BUY signal ---
        if (
            macd_hist > 0 and prev_macd <= 0  # MACD crossover
            and 45 <= rsi <= 72               # RSI in zone
            and close > sma20                 # Above trend
            and volume_ratio >= 1.2           # Volume confirmation
        ):
            direction = "BUY"
            # Confidence from signal strength
            confidence = min(0.95, 0.6 + (volume_ratio - 1) * 0.2 + (rsi - 45) / 200)

        # --- SHORT signal ---
        elif self.allow_short and (
            macd_hist < 0 and prev_macd >= 0  # MACD cross down
            and 28 <= rsi <= 55               # RSI in bearish zone
            and close < sma20                 # Below trend
            and volume_ratio >= 1.2
        ):
            direction = "SHORT"
            confidence = min(0.95, 0.6 + (volume_ratio - 1) * 0.2 + (55 - rsi) / 200)

        if direction is None or confidence < self.min_confidence:
            return None

        # Risk parameters
        stop_loss = self._calc_atr_stop(df, "BUY" if direction == "BUY" else "SELL")
        risk_per_share = abs(close - stop_loss)
        take_profit = close + (2.5 * risk_per_share if direction == "BUY" else -2.5 * risk_per_share)

        qty = self._calc_position_size(close, risk_pct=0.02)
        expected_profit = qty * abs(take_profit - close)

        reason = (
            f"Momentum BUY signal on {symbol}: "
            f"MACD histogram crossed positive (prev={prev_macd:.4f} → {macd_hist:.4f}), "
            f"RSI={rsi:.1f} (healthy momentum zone 45-72), "
            f"price {close:.2f} above SMA20 {sma20:.2f} ({(close/sma20-1)*100:+.1f}%), "
            f"volume {volume_ratio:.1f}x above average (confirming breakout). "
            f"Target risk/reward ratio: 1:{2.5:.1f}."
        ) if direction == "BUY" else (
            f"Momentum SHORT signal on {symbol}: "
            f"MACD histogram crossed negative (prev={prev_macd:.4f} → {macd_hist:.4f}), "
            f"RSI={rsi:.1f} (bearish momentum zone 28-55), "
            f"price {close:.2f} below SMA20 {sma20:.2f} ({(close/sma20-1)*100:+.1f}%), "
            f"volume {volume_ratio:.1f}x above average. "
            f"Target risk/reward ratio: 1:{2.5:.1f}."
        )

        return TradeSignal(
            symbol=symbol,
            direction=direction,
            strength=confidence,
            entry_price=close,
            stop_loss=stop_loss,
            take_profit=take_profit,
            expected_return_pct=abs(take_profit - close) / close * 100,
            expected_profit_hkd=expected_profit,
            reason=reason,
            steps=self._format_steps(direction, symbol, close, qty, stop_loss, take_profit),
            strategy_name=self.name,
            confidence=confidence,
        )
