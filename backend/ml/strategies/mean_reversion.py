"""
Mean Reversion Strategy - Buy dips, sell rips.
Works in range-bound HK market conditions.
Uses Bollinger Bands + RSI divergence.
"""
import pandas as pd
import numpy as np
from typing import Optional
from .strategy_base import BaseStrategy, TradeSignal


class MeanReversionStrategy(BaseStrategy):
    """
    Bollinger Band mean reversion with RSI confirmation.

    BUY when:
    - Price touches or crosses below lower BB
    - RSI < 35 (oversold)
    - Price starts recovering (today's close > yesterday's close)

    SHORT when:
    - Price touches or crosses above upper BB
    - RSI > 65 (overbought)
    - Price starts declining
    """

    def __init__(self, capital: float = 100000.0, allow_short: bool = True):
        super().__init__("MeanReversion_BB_RSI", capital)
        self.allow_short = allow_short

    def generate_signal(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        if len(df) < 25:
            return None

        required = ["Close", "BB_upper", "BB_lower", "BB_mid", "RSI_14", "ATR_14"]
        if not all(c in df.columns for c in required):
            return None

        close = df["Close"].iloc[-1]
        prev_close = df["Close"].iloc[-2]
        bb_upper = df["BB_upper"].iloc[-1]
        bb_lower = df["BB_lower"].iloc[-1]
        bb_mid = df["BB_mid"].iloc[-1]
        rsi = df["RSI_14"].iloc[-1]

        # BB position (0 = at lower, 1 = at upper)
        bb_range = bb_upper - bb_lower
        bb_pos = (close - bb_lower) / bb_range if bb_range > 0 else 0.5

        direction = None
        confidence = 0.0

        # BUY: price at/below lower BB, oversold, recovering
        if (
            bb_pos <= 0.15              # Near lower band
            and rsi < 38               # Oversold
            and close > prev_close     # Starting to recover
        ):
            direction = "BUY"
            # More oversold + lower BB → stronger signal
            rsi_score = (38 - rsi) / 38
            bb_score = (0.15 - bb_pos) / 0.15
            confidence = min(0.92, 0.55 + rsi_score * 0.2 + bb_score * 0.2)

        # SHORT: price at/above upper BB, overbought, declining
        elif self.allow_short and (
            bb_pos >= 0.85             # Near upper band
            and rsi > 62               # Overbought
            and close < prev_close     # Starting to decline
        ):
            direction = "SHORT"
            rsi_score = (rsi - 62) / (100 - 62)
            bb_score = (bb_pos - 0.85) / 0.15
            confidence = min(0.92, 0.55 + rsi_score * 0.2 + bb_score * 0.2)

        if direction is None or confidence < self.min_confidence:
            return None

        # Target: mean (BB midline), stop beyond the band
        atr = df["ATR_14"].iloc[-1]
        if direction == "BUY":
            stop_loss = close - 2.0 * atr
            take_profit = bb_mid               # Revert to mean
            if take_profit <= close:
                take_profit = close * 1.02
        else:
            stop_loss = close + 2.0 * atr
            take_profit = bb_mid
            if take_profit >= close:
                take_profit = close * 0.98

        qty = self._calc_position_size(close, risk_pct=0.015)
        expected_profit = qty * abs(take_profit - close)

        band_pct = (close - bb_lower) / close * 100 if direction == "BUY" else (bb_upper - close) / close * 100

        reason = (
            f"Mean Reversion {direction} on {symbol}: "
            f"Price {close:.2f} {'touched lower' if direction == 'BUY' else 'touched upper'} "
            f"Bollinger Band ({bb_lower:.2f}–{bb_upper:.2f}, mid {bb_mid:.2f}). "
            f"RSI={rsi:.1f} ({'oversold' if direction == 'BUY' else 'overbought'}). "
            f"Price is {band_pct:.1f}% from band edge. "
            f"Expecting reversion to mean {bb_mid:.2f} HKD ({abs(bb_mid-close)/close*100:.1f}% move)."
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
