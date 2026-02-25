"""
Trade Reflection Module - RL retrospective analysis.

After every trade closes, the system analyzes what happened,
categorizes any mistakes, and feeds insights back to improve
future strategy selection and RL agent training.
"""
import json
from datetime import datetime
from typing import Optional
from loguru import logger
from dataclasses import dataclass, asdict
from enum import Enum


class MistakeCategory(str, Enum):
    # Entry mistakes
    ENTRY_TIMING = "ENTRY_TIMING"           # Entered too early/late
    ENTRY_OVERSIZE = "ENTRY_OVERSIZE"       # Position too large
    ENTRY_AGAINST_TREND = "ENTRY_AGAINST_TREND"

    # Exit mistakes
    EXIT_EARLY = "EXIT_EARLY"               # Cut profit too soon
    EXIT_LATE = "EXIT_LATE"                 # Held loss too long
    STOP_LOSS_HIT = "STOP_LOSS_HIT"        # Stop loss triggered
    TAKE_PROFIT_HIT = "TAKE_PROFIT_HIT"    # Take profit hit

    # Market condition mistakes
    IGNORED_MACRO = "IGNORED_MACRO"         # Macro event missed
    LOW_LIQUIDITY = "LOW_LIQUIDITY"         # Illiquid stock
    HIGH_VOLATILITY = "HIGH_VOLATILITY"     # Unexpected vol spike

    # Strategy mistakes
    WRONG_STRATEGY = "WRONG_STRATEGY"       # Wrong strategy for regime
    SIGNAL_FALSE_POSITIVE = "SIGNAL_FALSE_POSITIVE"
    OVERTRADING = "OVERTRADING"

    NONE = "NONE"                           # No mistake - good trade


@dataclass
class TradeReflection:
    trade_id: int
    symbol: str
    direction: str
    entry_price: float
    exit_price: float
    realized_pnl: float
    was_successful: bool
    mistake_category: MistakeCategory
    what_went_wrong: str
    what_went_right: str
    lesson_learned: str
    improvement_suggestion: str
    market_context: dict
    confidence_score: float       # Agent's confidence at entry (0-1)
    timestamp: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["mistake_category"] = self.mistake_category.value
        return d


class TradeReflector:
    """
    Analyzes completed trades and generates reflection reports.

    This feeds back into:
    1. RL agent reward shaping
    2. Strategy selection logic
    3. Risk parameter tuning
    4. Human-readable trade journal
    """

    def __init__(self):
        self.reflections: list[TradeReflection] = []
        self.mistake_counts: dict[str, int] = {}

    def reflect(
        self,
        trade_id: int,
        symbol: str,
        direction: str,
        entry_price: float,
        exit_price: float,
        realized_pnl: float,
        entry_reason: str,
        market_data: dict,
        strategy_signals: dict,
        confidence: float = 0.5,
    ) -> TradeReflection:
        """
        Perform post-trade reflection and generate insight.
        """
        return_pct = (exit_price - entry_price) / entry_price * 100
        if direction == "SHORT":
            return_pct = -return_pct

        was_successful = realized_pnl > 0

        # --- Analyze what happened ---
        mistake = self._categorize_mistake(
            was_successful=was_successful,
            return_pct=return_pct,
            entry_reason=entry_reason,
            signals=strategy_signals,
            market_data=market_data,
        )

        what_went_wrong, what_went_right, lesson, suggestion = self._generate_analysis(
            mistake=mistake,
            direction=direction,
            return_pct=return_pct,
            realized_pnl=realized_pnl,
            signals=strategy_signals,
            confidence=confidence,
        )

        reflection = TradeReflection(
            trade_id=trade_id,
            symbol=symbol,
            direction=direction,
            entry_price=entry_price,
            exit_price=exit_price,
            realized_pnl=realized_pnl,
            was_successful=was_successful,
            mistake_category=mistake,
            what_went_wrong=what_went_wrong,
            what_went_right=what_went_right,
            lesson_learned=lesson,
            improvement_suggestion=suggestion,
            market_context=market_data,
            confidence_score=confidence,
            timestamp=datetime.utcnow().isoformat(),
        )

        self.reflections.append(reflection)
        self.mistake_counts[mistake.value] = self.mistake_counts.get(mistake.value, 0) + 1

        # Log reflection
        emoji = "✅" if was_successful else "❌"
        logger.info(f"{emoji} REFLECTION | {symbol} | PnL: {realized_pnl:+.0f} HKD ({return_pct:+.1f}%)")
        logger.info(f"   Mistake: {mistake.value}")
        logger.info(f"   Lesson: {lesson}")

        return reflection

    def _categorize_mistake(
        self,
        was_successful: bool,
        return_pct: float,
        entry_reason: str,
        signals: dict,
        market_data: dict,
    ) -> MistakeCategory:
        if was_successful:
            return MistakeCategory.NONE

        rsi = signals.get("RSI_14", 50)
        macd_hist = signals.get("MACD_hist", 0)
        volatility = market_data.get("volatility", 0.02)
        volume_ratio = market_data.get("volume_ratio", 1.0)

        # Heuristic mistake classification
        if abs(return_pct) > 5 and volatility > 0.04:
            return MistakeCategory.HIGH_VOLATILITY

        if volume_ratio < 0.3:
            return MistakeCategory.LOW_LIQUIDITY

        if (rsi > 80 and "BUY" in entry_reason.upper()) or (rsi < 20 and "SELL" in entry_reason.upper()):
            return MistakeCategory.ENTRY_AGAINST_TREND

        if return_pct < -3 and abs(return_pct) < 6:
            return MistakeCategory.STOP_LOSS_HIT

        if return_pct > -1:  # Small loss - timing issue
            return MistakeCategory.ENTRY_TIMING

        return MistakeCategory.WRONG_STRATEGY

    def _generate_analysis(
        self,
        mistake: MistakeCategory,
        direction: str,
        return_pct: float,
        realized_pnl: float,
        signals: dict,
        confidence: float,
    ) -> tuple[str, str, str, str]:

        templates = {
            MistakeCategory.NONE: (
                "No significant mistakes identified.",
                f"Good {direction} signal execution. Return {return_pct:+.1f}%.",
                "Continue applying this pattern when similar signals appear.",
                "Consider slightly larger position size for high-confidence setups.",
            ),
            MistakeCategory.ENTRY_TIMING: (
                f"Entry timing was suboptimal. Entered at suboptimal price, RSI={signals.get('RSI_14', 'N/A'):.0f}.",
                "Signal direction was correct but timing offset reduced profit.",
                "Wait for confirmation signal (e.g., MACD crossover) before entry.",
                "Add 1-bar confirmation delay to entry logic for this strategy.",
            ),
            MistakeCategory.HIGH_VOLATILITY: (
                f"Position taken during high volatility period (vol={signals.get('Volatility_20', 0):.1%}).",
                "Trade direction may have been correct but vol created large adverse moves.",
                "Reduce position size by 50% when realized volatility > 3% daily.",
                "Add volatility filter: skip trades when ATR > 2x average.",
            ),
            MistakeCategory.ENTRY_AGAINST_TREND: (
                f"Traded against the primary trend. RSI={signals.get('RSI_14', 'N/A'):.0f} indicated overbought/oversold.",
                "Entry signal was generated but primary trend was opposing.",
                "Never fight the primary trend. Require trend alignment before entry.",
                "Add trend filter: only trade in direction of 50-day MA slope.",
            ),
            MistakeCategory.WRONG_STRATEGY: (
                "Wrong strategy applied for current market regime (trending vs ranging).",
                "Signal generation was working but market was not in expected regime.",
                "Identify market regime (trending/ranging) before selecting strategy.",
                "Implement regime detection using ADX > 25 for trending, < 20 for ranging.",
            ),
            MistakeCategory.STOP_LOSS_HIT: (
                "Stop loss was triggered. Risk management worked correctly.",
                "Stop loss protected capital from larger loss.",
                "Stop loss was set appropriately. Analyze whether entry signal quality can be improved.",
                "Review entry criteria - if stop loss hit rate > 40%, tighten entry filters.",
            ),
        }

        default = (
            f"Trade resulted in {realized_pnl:+.0f} HKD loss.",
            "Signals generated but outcome was negative.",
            "Review this trade pattern and reduce frequency.",
            "Add additional confirmation before similar trades.",
        )

        return templates.get(mistake, default)

    def get_summary_stats(self) -> dict:
        """Aggregate reflection statistics for dashboard."""
        if not self.reflections:
            return {}

        total = len(self.reflections)
        wins = sum(1 for r in self.reflections if r.was_successful)
        total_pnl = sum(r.realized_pnl for r in self.reflections)
        avg_confidence = sum(r.confidence_score for r in self.reflections) / total

        top_mistake = max(self.mistake_counts, key=self.mistake_counts.get) if self.mistake_counts else "NONE"

        return {
            "total_reflections": total,
            "win_rate": wins / total,
            "total_pnl_hkd": total_pnl,
            "avg_entry_confidence": avg_confidence,
            "top_mistake_category": top_mistake,
            "mistake_distribution": self.mistake_counts,
        }

    def get_recent_lessons(self, n: int = 5) -> list[str]:
        """Get latest N lessons for display."""
        recent = self.reflections[-n:]
        return [f"[{r.symbol}] {r.lesson_learned}" for r in reversed(recent)]
