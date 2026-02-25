"""
Base class for all trading strategies.
Each strategy must provide: signal(), justify(), and expected_profit().
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import pandas as pd
import numpy as np


@dataclass
class TradeSignal:
    symbol: str
    direction: str              # "BUY", "SELL", "SHORT", "COVER", "HOLD"
    strength: float             # 0.0 to 1.0
    entry_price: float
    stop_loss: float
    take_profit: float
    expected_return_pct: float
    expected_profit_hkd: float
    reason: str                 # Human-readable justification
    steps: list[str]            # Specific execution steps
    strategy_name: str
    confidence: float           # 0.0 to 1.0


class BaseStrategy(ABC):
    """Base class for all trading strategies."""

    def __init__(self, name: str, capital: float = 100000.0):
        self.name = name
        self.capital = capital
        self.min_confidence = 0.6   # Minimum confidence to generate signal

    @abstractmethod
    def generate_signal(self, df: pd.DataFrame, symbol: str) -> Optional[TradeSignal]:
        """Generate a trade signal from market data."""
        pass

    def _calc_position_size(self, price: float, risk_pct: float = 0.02) -> int:
        """Kelly/fixed-fraction position sizing. Returns number of shares."""
        risk_amount = self.capital * risk_pct
        # Round to HK lot sizes (typically 100 or 500 shares)
        shares = int(risk_amount / price / 100) * 100
        return max(shares, 100)

    def _calc_atr_stop(self, df: pd.DataFrame, direction: str, multiplier: float = 2.0) -> float:
        """ATR-based stop loss."""
        atr = df["ATR_14"].iloc[-1] if "ATR_14" in df else df["Close"].std()
        price = df["Close"].iloc[-1]
        if direction == "BUY":
            return price - multiplier * atr
        return price + multiplier * atr

    def _format_steps(self, direction: str, symbol: str, price: float, qty: int,
                      stop: float, target: float) -> list[str]:
        return [
            f"1. Confirm {symbol} price is near {price:.2f} HKD",
            f"2. Place {direction} order: {qty} shares @ {price:.2f} HKD",
            f"3. Set stop loss at {stop:.2f} HKD ({abs(price-stop)/price*100:.1f}% risk)",
            f"4. Set take profit at {target:.2f} HKD ({abs(target-price)/price*100:.1f}% gain)",
            f"5. Monitor position - review if price drops below {stop*0.98:.2f} HKD",
            f"6. Max hold period: 5 trading days",
        ]
