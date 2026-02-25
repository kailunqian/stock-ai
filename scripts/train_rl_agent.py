#!/usr/bin/env python3
"""
Train the RL agent on historical HK stock data.
Run this to create/update the trading model.

Usage:
    python scripts/train_rl_agent.py --symbol 00700.HK --steps 500000
    python scripts/train_rl_agent.py --portfolio   # Train on multiple stocks
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--symbol", default="00700.HK")
    parser.add_argument("--steps", type=int, default=500_000)
    parser.add_argument("--portfolio", action="store_true")
    args = parser.parse_args()

    from data.collectors.hk_data_collector import HKDataCollector, HK_UNIVERSE
    from ml.agents.rl_agent import RLTradingAgent

    collector = HKDataCollector()
    agent = RLTradingAgent()

    if args.portfolio:
        # Train on multiple stocks sequentially
        for sym in list(HK_UNIVERSE.keys())[:5]:
            print(f"\nTraining on {sym}...")
            df = collector.get_ohlcv(sym, period="3y")
            if len(df) < 200:
                continue
            split = int(len(df) * 0.8)
            agent.train(df.iloc[:split], df.iloc[split:], total_timesteps=200_000)
    else:
        df = collector.get_ohlcv(args.symbol, period="3y")
        split = int(len(df) * 0.8)
        print(f"Training on {args.symbol}: {len(df)} bars")
        result = agent.train(
            train_df=df.iloc[:split],
            eval_df=df.iloc[split:],
            total_timesteps=args.steps,
        )
        print(f"Model saved: {result['model_path']}")

        # Evaluate
        metrics = agent.evaluate_on_history(df.iloc[split:])
        print("\nEvaluation Results:")
        for k, v in metrics.items():
            print(f"  {k}: {v:.2f}" if isinstance(v, float) else f"  {k}: {v}")


if __name__ == "__main__":
    main()
