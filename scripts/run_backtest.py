#!/usr/bin/env python3
"""
Run historical backtest to validate strategies before live trading.

Usage:
    python scripts/run_backtest.py --symbol 00700.HK --year 2024
    python scripts/run_backtest.py --portfolio --year 2024
    python scripts/run_backtest.py --smoke-test  # Quick CI check
"""
import sys
import argparse
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from loguru import logger


def main():
    parser = argparse.ArgumentParser(description="HK Stock Backtester")
    parser.add_argument("--symbol", default="00700.HK", help="Stock symbol")
    parser.add_argument("--year", type=int, default=2024, help="Backtest year")
    parser.add_argument("--start", help="Start date YYYY-MM-DD")
    parser.add_argument("--end", help="End date YYYY-MM-DD")
    parser.add_argument("--capital", type=float, default=100000.0)
    parser.add_argument("--portfolio", action="store_true", help="Run portfolio backtest")
    parser.add_argument("--smoke-test", action="store_true", help="Quick smoke test for CI")
    args = parser.parse_args()

    start = args.start or f"{args.year}-01-01"
    end = args.end or f"{args.year}-12-31"

    from ml.backtesting.backtest_engine import BacktestEngine
    engine = BacktestEngine(initial_capital=args.capital)

    if args.smoke_test:
        logger.info("Running smoke backtest on 00700.HK 2024...")
        result = engine.run("00700.HK", "2024-06-01", "2024-09-30")
        logger.info(f"Smoke test result: return={result.total_return_pct:+.1f}%")
        sys.exit(0)

    if args.portfolio:
        from data.collectors.hk_data_collector import HK_UNIVERSE
        logger.info(f"Portfolio backtest: {len(HK_UNIVERSE)} stocks | {start} → {end}")
        results = engine.run_portfolio_backtest(
            symbols=list(HK_UNIVERSE.keys()),
            start_date=start,
            end_date=end,
        )
        print("\n" + "="*60)
        print("PORTFOLIO BACKTEST RESULTS")
        print("="*60)
        print(f"Avg Return:   {results['portfolio_avg_return_pct']:+.1f}%")
        print(f"Best Stock:   {results['best_stock']}")
        print(f"Worst Stock:  {results['worst_stock']}")
        print(f"Stocks Tested: {results.get('num_stocks', 0)}")
    else:
        logger.info(f"Backtesting {args.symbol} | {start} → {end}")
        result = engine.run(args.symbol, start, end)
        print("\n" + "="*60)
        print(f"BACKTEST: {result.symbol}")
        print("="*60)
        print(f"Period:          {result.period}")
        print(f"Initial Capital: HK${result.initial_capital:,.0f}")
        print(f"Final Capital:   HK${result.final_capital:,.0f}")
        print(f"Total Return:    {result.total_return_pct:+.1f}%")
        print(f"Ann. Return:     {result.annualized_return_pct:+.1f}%")
        print(f"Sharpe Ratio:    {result.sharpe_ratio:.2f}")
        print(f"Max Drawdown:    {result.max_drawdown_pct:.1f}%")
        print(f"Win Rate:        {result.win_rate:.1%}")
        print(f"Profit Factor:   {result.profit_factor:.2f}")
        print(f"Total Trades:    {result.total_trades}")
        print(f"Avg Trade P&L:   HK${result.avg_trade_pnl:,.0f}")
        print("="*60)

        if result.trades:
            print("\nLAST 10 TRADES:")
            for t in result.trades[-10:]:
                sign = "✅" if t.net_pnl > 0 else "❌"
                print(f"  {sign} {t.direction:5s} {t.entry_date} → {t.exit_date} "
                      f"@ {t.entry_price:.2f}→{t.exit_price:.2f} "
                      f"P&L: {t.net_pnl:+,.0f} HKD [{t.exit_reason}]")


if __name__ == "__main__":
    main()
