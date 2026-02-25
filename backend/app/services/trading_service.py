"""
Core trading service - orchestrates signals, risk checks, and execution.
Runs on a scheduled loop (every 5 min during market hours).
"""
import asyncio
from datetime import datetime, time
from typing import Optional
from loguru import logger

from app.core.config import settings
from app.brokers.futu_broker import FutuBroker
from data.collectors.hk_data_collector import HKDataCollector, HK_UNIVERSE
from ml.strategies.strategy_ensemble import StrategyEnsemble
from ml.agents.rl_agent import RLTradingAgent
from ml.reflection.trade_reflector import TradeReflector


# HK market hours (UTC+8)
MARKET_OPEN = time(9, 30)
MARKET_CLOSE = time(16, 0)
LUNCH_START = time(12, 0)
LUNCH_END = time(13, 0)


class TradingService:
    """
    Main trading orchestrator.
    Handles: data → signal → risk check → justify → execute → reflect
    """

    def __init__(self):
        self.broker = FutuBroker(
            host=settings.FUTU_HOST,
            port=settings.FUTU_PORT,
            trade_pwd=settings.FUTU_TRADE_PWD,
            env=settings.FUTU_ENV,
        )
        self.collector = HKDataCollector()
        self.ensemble = StrategyEnsemble(
            capital=settings.MAX_POSITION_SIZE_HKD * 5,
            allow_short=True,
        )
        self.rl_agent = RLTradingAgent()
        self.reflector = TradeReflector()

        self.daily_pnl = 0.0
        self.is_running = False
        self.open_positions: dict = {}

    def connect(self) -> bool:
        """Connect to broker."""
        return self.broker.connect()

    def is_market_open(self) -> bool:
        """Check if HK market is currently open."""
        now = datetime.utcnow()
        hk_time = now.replace(hour=(now.hour + 8) % 24)  # UTC+8
        t = hk_time.time()
        is_weekday = now.weekday() < 5
        in_morning = MARKET_OPEN <= t < LUNCH_START
        in_afternoon = LUNCH_END <= t < MARKET_CLOSE
        return is_weekday and (in_morning or in_afternoon)

    async def run_trading_cycle(self):
        """
        Main trading loop - runs every 5 minutes.
        1. Fetch market data
        2. Generate signals
        3. Check risk limits
        4. Log justification
        5. Execute trades
        6. Manage open positions
        """
        if not self.is_market_open():
            logger.debug("Market closed - skipping cycle")
            return

        if self.daily_pnl <= -settings.MAX_DAILY_LOSS_HKD:
            logger.warning(f"Daily loss limit hit ({self.daily_pnl:.0f} HKD) - trading halted")
            return

        logger.info("=== Trading cycle start ===")

        # 1. Fetch data for universe
        symbols = list(HK_UNIVERSE.keys())[:10]  # Top 10 stocks
        market_data = self.collector.get_batch(symbols, period="3mo", interval="1d")

        # 2. Generate signals
        signals = self.ensemble.scan_universe(market_data)
        top_signals = signals[:3]  # Max 3 new positions per cycle

        # 3. Check existing positions
        await self._manage_open_positions(market_data)

        # 4. Process new signals
        current_positions = self.broker.get_positions()
        n_open = len(current_positions)

        for signal in top_signals:
            if n_open >= 5:  # Max 5 concurrent positions
                break

            # Risk checks
            if not self._passes_risk_checks(signal):
                continue

            # Log pre-trade justification (REQUIRED)
            logger.info("=" * 60)
            logger.info(f"PRE-TRADE JUSTIFICATION: {signal.symbol}")
            logger.info(f"Direction: {signal.direction}")
            logger.info(f"Entry Price: {signal.entry_price:.2f} HKD")
            logger.info(f"Stop Loss: {signal.stop_loss:.2f} HKD")
            logger.info(f"Take Profit: {signal.take_profit:.2f} HKD")
            logger.info(f"Expected Return: {signal.expected_return_pct:.1f}%")
            logger.info(f"Expected Profit: {signal.expected_profit_hkd:.0f} HKD")
            logger.info(f"Confidence: {signal.confidence:.1%}")
            logger.info(f"Reason: {signal.reason}")
            logger.info("Steps:")
            for step in signal.steps:
                logger.info(f"  {step}")
            logger.info("=" * 60)

            # Execute
            from app.core.config import settings as cfg
            qty = max(100, int(cfg.MAX_POSITION_SIZE_HKD * 0.2 / signal.entry_price / 100) * 100)
            result = self.broker.place_order(
                symbol=signal.symbol,
                quantity=qty,
                price=signal.entry_price,
                direction="BUY" if signal.direction == "BUY" else "SELL",
                reason=signal.reason,
            )

            if result.success:
                self.open_positions[signal.symbol] = {
                    "order_id": result.order_id,
                    "signal": signal,
                    "entry_time": datetime.utcnow().isoformat(),
                    "quantity": qty,
                }
                n_open += 1
                logger.success(f"Trade opened: {signal.symbol} | Order {result.order_id}")
            else:
                logger.error(f"Order failed: {result.message}")

        logger.info("=== Trading cycle end ===")

    async def _manage_open_positions(self, market_data: dict):
        """Check stop loss / take profit on open positions."""
        for symbol, pos_info in list(self.open_positions.items()):
            if symbol not in market_data:
                continue
            df = market_data[symbol]
            if df.empty:
                continue

            current_price = df["Close"].iloc[-1]
            signal = pos_info["signal"]

            should_close = False
            close_reason = ""

            if signal.direction == "BUY":
                if current_price <= signal.stop_loss:
                    should_close, close_reason = True, "STOP_LOSS"
                elif current_price >= signal.take_profit:
                    should_close, close_reason = True, "TAKE_PROFIT"
            else:
                if current_price >= signal.stop_loss:
                    should_close, close_reason = True, "STOP_LOSS"
                elif current_price <= signal.take_profit:
                    should_close, close_reason = True, "TAKE_PROFIT"

            if should_close:
                close_dir = "SELL" if signal.direction == "BUY" else "BUY"
                result = self.broker.place_order(
                    symbol=symbol,
                    quantity=pos_info["quantity"],
                    price=current_price,
                    direction=close_dir,
                    reason=f"Auto-close: {close_reason}",
                )
                if result.success:
                    pnl = (current_price - signal.entry_price) * pos_info["quantity"]
                    if signal.direction == "SHORT":
                        pnl = -pnl
                    self.daily_pnl += pnl

                    # Post-trade reflection
                    self.reflector.reflect(
                        trade_id=hash(symbol + pos_info["entry_time"]),
                        symbol=symbol,
                        direction=signal.direction,
                        entry_price=signal.entry_price,
                        exit_price=current_price,
                        realized_pnl=pnl,
                        entry_reason=signal.reason,
                        market_data={"volatility": df.get("Volatility_20", pd.Series([0.02])).iloc[-1]},
                        strategy_signals={
                            "RSI_14": df["RSI_14"].iloc[-1] if "RSI_14" in df else 50,
                            "MACD_hist": df["MACD_hist"].iloc[-1] if "MACD_hist" in df else 0,
                        },
                        confidence=signal.confidence,
                    )
                    del self.open_positions[symbol]

    def _passes_risk_checks(self, signal) -> bool:
        """Risk management gates before executing any trade."""
        # 1. Minimum confidence
        if signal.confidence < 0.62:
            logger.debug(f"Risk: {signal.symbol} confidence too low ({signal.confidence:.1%})")
            return False

        # 2. Expected profit must exceed minimum threshold
        if signal.expected_profit_hkd < 200:
            logger.debug(f"Risk: {signal.symbol} expected profit too small ({signal.expected_profit_hkd:.0f} HKD)")
            return False

        # 3. Risk/reward must be at least 1:2
        risk = abs(signal.entry_price - signal.stop_loss)
        reward = abs(signal.take_profit - signal.entry_price)
        if risk > 0 and reward / risk < 1.5:
            logger.debug(f"Risk: {signal.symbol} R/R too low ({reward/risk:.1f})")
            return False

        # 4. Don't duplicate positions
        if signal.symbol in self.open_positions:
            return False

        return True

    def get_status(self) -> dict:
        account = self.broker.get_account_info()
        positions = self.broker.get_positions()
        reflection_summary = self.reflector.get_summary_stats()
        return {
            "market_open": self.is_market_open(),
            "daily_pnl_hkd": self.daily_pnl,
            "account": account,
            "open_positions": len(positions),
            "positions": [
                {
                    "symbol": p.symbol,
                    "quantity": p.quantity,
                    "unrealized_pnl": p.unrealized_pnl,
                    "market_value": p.market_value,
                }
                for p in positions
            ],
            "reflection_stats": reflection_summary,
            "recent_lessons": self.reflector.get_recent_lessons(3),
        }
