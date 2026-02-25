"""
Backtesting Engine - validate strategies on historical HK data.
Run this before any live trading to verify performance.

Usage:
    python scripts/run_backtest.py --year 2024 --symbol 00700.HK
"""
import pandas as pd
import numpy as np
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional
from loguru import logger

from ml.strategies.strategy_ensemble import StrategyEnsemble
from data.collectors.hk_data_collector import HKDataCollector


@dataclass
class BacktestTrade:
    symbol: str
    direction: str
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    quantity: int
    gross_pnl: float
    commission: float
    net_pnl: float
    return_pct: float
    strategy_name: str
    reason: str
    stop_loss: float
    take_profit: float
    exit_reason: str         # "TAKE_PROFIT", "STOP_LOSS", "TIME_EXIT"


@dataclass
class BacktestResult:
    symbol: str
    period: str
    initial_capital: float
    final_capital: float
    total_return_pct: float
    annualized_return_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown_pct: float
    win_rate: float
    profit_factor: float
    total_trades: int
    avg_trade_pnl: float
    best_trade_pnl: float
    worst_trade_pnl: float
    trades: list[BacktestTrade] = field(default_factory=list)
    equity_curve: list[float] = field(default_factory=list)


class BacktestEngine:
    """
    Event-driven backtester for HK stock strategies.

    Simulates realistic trading with:
    - Transaction costs (0.15% round trip, stamp duty)
    - Slippage (0.05%)
    - HK round lot sizes
    - Short selling constraints
    """

    # HK transaction costs
    COMMISSION_PCT = 0.00125     # 0.125% per side
    STAMP_DUTY_PCT = 0.001       # 0.1% (buy only in HK)
    SLIPPAGE_PCT = 0.0005        # 0.05% slippage

    def __init__(
        self,
        initial_capital: float = 100000.0,
        max_positions: int = 5,
        position_size_pct: float = 0.20,     # 20% per position
    ):
        self.initial_capital = initial_capital
        self.max_positions = max_positions
        self.position_size_pct = position_size_pct
        self.ensemble = StrategyEnsemble(capital=initial_capital, allow_short=True)
        self.collector = HKDataCollector()

    def run(
        self,
        symbol: str,
        start_date: str = "2024-01-01",
        end_date: str = "2024-12-31",
        interval: str = "1d",
    ) -> BacktestResult:
        """
        Run full backtest on a single symbol over date range.
        """
        logger.info(f"Backtest: {symbol} | {start_date} → {end_date}")

        # Fetch data
        df = self.collector.get_ohlcv(symbol, period="2y", interval=interval, use_cache=False)

        if df.empty or len(df) < 50:
            logger.error(f"Insufficient data for {symbol}")
            return self._empty_result(symbol, start_date, end_date)

        # Filter date range
        df.index = pd.to_datetime(df.index)
        df = df[(df.index >= start_date) & (df.index <= end_date)]

        if len(df) < 30:
            logger.warning(f"Only {len(df)} bars after filtering")
            return self._empty_result(symbol, start_date, end_date)

        # Run simulation
        trades = []
        capital = self.initial_capital
        equity_curve = [capital]
        position = None   # Active position dict or None

        for i in range(30, len(df)):
            window = df.iloc[:i]
            current_bar = df.iloc[i]
            date_str = str(df.index[i].date())

            # === Check exit conditions for open position ===
            if position:
                close = current_bar["Close"]
                exit_reason = None

                if position["direction"] == "BUY":
                    if close <= position["stop_loss"]:
                        exit_reason = "STOP_LOSS"
                    elif close >= position["take_profit"]:
                        exit_reason = "TAKE_PROFIT"
                    elif i - position["entry_idx"] >= 5:  # 5-day max hold
                        exit_reason = "TIME_EXIT"
                else:  # SHORT
                    if close >= position["stop_loss"]:
                        exit_reason = "STOP_LOSS"
                    elif close <= position["take_profit"]:
                        exit_reason = "TAKE_PROFIT"
                    elif i - position["entry_idx"] >= 5:
                        exit_reason = "TIME_EXIT"

                if exit_reason:
                    exit_price = close * (1 + self.SLIPPAGE_PCT)
                    trade = self._close_position(position, exit_price, date_str, exit_reason)
                    trades.append(trade)
                    capital += trade.net_pnl
                    position = None
                    equity_curve.append(capital)
                    continue

            # === Check for new entry signal ===
            if position is None and len(window) >= 30:
                signal = self.ensemble.analyze(window, symbol)

                if signal and signal.direction in ("BUY", "SHORT"):
                    entry_price = signal.entry_price * (1 + self.SLIPPAGE_PCT)
                    invest = capital * self.position_size_pct
                    qty = max(100, int(invest / entry_price / 100) * 100)
                    cost = qty * entry_price * (1 + self.COMMISSION_PCT + (self.STAMP_DUTY_PCT if signal.direction == "BUY" else 0))

                    if cost <= capital * 0.95:  # Leave 5% buffer
                        position = {
                            "direction": signal.direction,
                            "entry_price": entry_price,
                            "entry_date": date_str,
                            "entry_idx": i,
                            "quantity": qty,
                            "stop_loss": signal.stop_loss,
                            "take_profit": signal.take_profit,
                            "strategy_name": signal.strategy_name,
                            "reason": signal.reason,
                        }
                        capital -= cost if signal.direction == "BUY" else 0

            equity_curve.append(capital)

        # Close any remaining position at end
        if position:
            final_price = df["Close"].iloc[-1]
            trade = self._close_position(position, final_price, str(df.index[-1].date()), "TIME_EXIT")
            trades.append(trade)
            capital += trade.net_pnl

        return self._compute_metrics(symbol, f"{start_date}/{end_date}", trades, equity_curve)

    def _close_position(self, pos: dict, exit_price: float, exit_date: str, exit_reason: str) -> BacktestTrade:
        direction = pos["direction"]
        qty = pos["quantity"]
        entry = pos["entry_price"]
        commission = qty * exit_price * self.COMMISSION_PCT

        if direction == "BUY":
            gross_pnl = qty * (exit_price - entry)
        else:
            gross_pnl = qty * (entry - exit_price)

        net_pnl = gross_pnl - commission
        return_pct = gross_pnl / (qty * entry) * 100

        return BacktestTrade(
            symbol="",
            direction=direction,
            entry_date=pos["entry_date"],
            exit_date=exit_date,
            entry_price=entry,
            exit_price=exit_price,
            quantity=qty,
            gross_pnl=gross_pnl,
            commission=commission,
            net_pnl=net_pnl,
            return_pct=return_pct,
            strategy_name=pos["strategy_name"],
            reason=pos["reason"],
            stop_loss=pos["stop_loss"],
            take_profit=pos["take_profit"],
            exit_reason=exit_reason,
        )

    def _compute_metrics(
        self,
        symbol: str,
        period: str,
        trades: list[BacktestTrade],
        equity: list[float],
    ) -> BacktestResult:
        final_cap = equity[-1] if equity else self.initial_capital
        total_return = (final_cap / self.initial_capital - 1) * 100

        if not trades:
            return BacktestResult(
                symbol=symbol, period=period,
                initial_capital=self.initial_capital,
                final_capital=final_cap,
                total_return_pct=total_return,
                annualized_return_pct=0,
                sharpe_ratio=0, sortino_ratio=0,
                max_drawdown_pct=0, win_rate=0,
                profit_factor=0, total_trades=0,
                avg_trade_pnl=0, best_trade_pnl=0,
                worst_trade_pnl=0, trades=[], equity_curve=equity,
            )

        eq = np.array(equity)
        returns = np.diff(eq) / eq[:-1]
        sharpe = returns.mean() / (returns.std() + 1e-8) * np.sqrt(252)
        neg_returns = returns[returns < 0]
        sortino = returns.mean() / (neg_returns.std() + 1e-8) * np.sqrt(252) if len(neg_returns) > 0 else sharpe
        rolling_max = np.maximum.accumulate(eq)
        drawdowns = (eq - rolling_max) / rolling_max
        max_dd = float(drawdowns.min() * 100)

        pnls = [t.net_pnl for t in trades]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        win_rate = len(wins) / len(pnls)
        profit_factor = sum(wins) / abs(sum(losses)) if losses else float("inf")
        n_years = max(len(equity) / 252, 0.01)
        ann_return = ((1 + total_return / 100) ** (1 / n_years) - 1) * 100

        logger.success(
            f"Backtest {symbol} | Return: {total_return:+.1f}% | "
            f"Sharpe: {sharpe:.2f} | MaxDD: {max_dd:.1f}% | "
            f"WinRate: {win_rate:.1%} | Trades: {len(trades)}"
        )

        return BacktestResult(
            symbol=symbol, period=period,
            initial_capital=self.initial_capital,
            final_capital=final_cap,
            total_return_pct=total_return,
            annualized_return_pct=ann_return,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            max_drawdown_pct=max_dd,
            win_rate=win_rate,
            profit_factor=profit_factor,
            total_trades=len(trades),
            avg_trade_pnl=np.mean(pnls),
            best_trade_pnl=max(pnls),
            worst_trade_pnl=min(pnls),
            trades=trades,
            equity_curve=equity,
        )

    def _empty_result(self, symbol: str, start: str, end: str) -> BacktestResult:
        return BacktestResult(
            symbol=symbol, period=f"{start}/{end}",
            initial_capital=self.initial_capital,
            final_capital=self.initial_capital,
            total_return_pct=0, annualized_return_pct=0,
            sharpe_ratio=0, sortino_ratio=0, max_drawdown_pct=0,
            win_rate=0, profit_factor=0, total_trades=0,
            avg_trade_pnl=0, best_trade_pnl=0, worst_trade_pnl=0,
        )

    def run_portfolio_backtest(
        self,
        symbols: list[str],
        start_date: str = "2024-01-01",
        end_date: str = "2024-12-31",
    ) -> dict:
        """Run backtest across a portfolio of HK stocks."""
        results = {}
        all_returns = []

        for sym in symbols:
            try:
                result = self.run(sym, start_date, end_date)
                results[sym] = result
                all_returns.append(result.total_return_pct)
            except Exception as e:
                logger.error(f"Backtest failed for {sym}: {e}")

        if all_returns:
            portfolio_return = np.mean(all_returns)
            logger.info(f"Portfolio avg return: {portfolio_return:+.1f}%")

        return {
            "individual": results,
            "portfolio_avg_return_pct": np.mean(all_returns) if all_returns else 0,
            "best_stock": max(results, key=lambda k: results[k].total_return_pct) if results else None,
            "worst_stock": min(results, key=lambda k: results[k].total_return_pct) if results else None,
        }
