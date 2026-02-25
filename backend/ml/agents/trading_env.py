"""
Custom OpenAI Gym environment for HK stock trading.
Used to train the RL agent via Stable-Baselines3.
"""
import gymnasium as gym
from gymnasium import spaces
import numpy as np
import pandas as pd
from typing import Optional, Tuple
from loguru import logger


class HKTradingEnv(gym.Env):
    """
    HK Stock Trading Environment for RL.

    Observation space: OHLCV + technical indicators (normalized)
    Action space: {0: HOLD, 1: BUY, 2: SELL/SHORT}

    Reward: Risk-adjusted return (Sharpe-based)
    """

    metadata = {"render_modes": ["human"]}

    def __init__(
        self,
        df: pd.DataFrame,
        initial_capital: float = 100000.0,   # 100k HKD
        transaction_cost: float = 0.001,      # 0.1% commission
        short_selling: bool = True,
        window_size: int = 20,
        max_position_pct: float = 0.25,       # max 25% per position
    ):
        super().__init__()

        self.df = df.reset_index(drop=True)
        self.initial_capital = initial_capital
        self.transaction_cost = transaction_cost
        self.short_selling = short_selling
        self.window_size = window_size
        self.max_position_pct = max_position_pct

        # Feature columns for observation
        self.feature_cols = [
            "Returns", "Log_Returns", "Volatility_20",
            "Price_vs_SMA20", "RSI_14", "MACD_hist",
            "BB_upper", "BB_lower", "ATR_14",
            "Stoch_K", "OBV", "Volume",
        ]
        # Filter to available columns
        self.feature_cols = [c for c in self.feature_cols if c in df.columns]

        n_features = len(self.feature_cols) + 3  # + position, cash_ratio, step_ratio

        # Observation: window of market features + portfolio state
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(window_size, n_features),
            dtype=np.float32,
        )

        # Actions: 0=HOLD, 1=BUY (25% capital), 2=SELL/SHORT
        self.action_space = spaces.Discrete(3)

        self._reset_state()

    def _reset_state(self):
        self.current_step = self.window_size
        self.cash = self.initial_capital
        self.position = 0            # shares held (negative = short)
        self.portfolio_value = self.initial_capital
        self.trade_history = []
        self.returns_history = []
        self.entry_price = 0.0

    def reset(self, seed=None, options=None) -> Tuple[np.ndarray, dict]:
        super().reset(seed=seed)
        self._reset_state()
        obs = self._get_observation()
        return obs, {}

    def step(self, action: int) -> Tuple[np.ndarray, float, bool, bool, dict]:
        current_price = self.df["Close"].iloc[self.current_step]
        prev_portfolio = self.portfolio_value

        reward = 0.0
        info = {"action": action, "price": current_price}

        if action == 1:  # BUY
            if self.position <= 0:
                # Close short if exists
                if self.position < 0:
                    self.cash += current_price * abs(self.position) * (1 - self.transaction_cost)
                    self.position = 0

                # Open long
                invest = self.cash * self.max_position_pct
                shares = int(invest / current_price / 100) * 100  # round lot HK
                cost = shares * current_price * (1 + self.transaction_cost)
                if shares > 0 and cost <= self.cash:
                    self.position = shares
                    self.cash -= cost
                    self.entry_price = current_price
                    info["trade"] = f"BUY {shares} @ {current_price:.2f}"

        elif action == 2:  # SELL or SHORT
            if self.position > 0:
                # Close long
                proceeds = self.position * current_price * (1 - self.transaction_cost)
                self.cash += proceeds
                pnl = (current_price - self.entry_price) * self.position
                self.trade_history.append({"pnl": pnl, "price": current_price})
                self.position = 0
                info["trade"] = f"SELL @ {current_price:.2f} pnl={pnl:.1f}"

            elif self.short_selling and self.position == 0:
                # Open short
                invest = self.cash * self.max_position_pct
                shares = int(invest / current_price / 100) * 100
                if shares > 0:
                    self.position = -shares
                    self.entry_price = current_price
                    info["trade"] = f"SHORT {shares} @ {current_price:.2f}"

        # Update portfolio value
        position_value = self.position * current_price
        self.portfolio_value = self.cash + max(position_value, 0)

        # Reward: period return with drawdown penalty
        period_return = (self.portfolio_value - prev_portfolio) / prev_portfolio
        self.returns_history.append(period_return)

        # Sharpe-like reward
        if len(self.returns_history) > 10:
            r_arr = np.array(self.returns_history[-20:])
            sharpe = r_arr.mean() / (r_arr.std() + 1e-8)
            reward = float(sharpe)
        else:
            reward = period_return * 100

        self.current_step += 1
        done = self.current_step >= len(self.df) - 1
        obs = self._get_observation()

        info["portfolio_value"] = self.portfolio_value
        info["cash"] = self.cash
        info["position"] = self.position

        return obs, reward, done, False, info

    def _get_observation(self) -> np.ndarray:
        start = self.current_step - self.window_size
        end = self.current_step

        window = self.df[self.feature_cols].iloc[start:end].values.astype(np.float32)

        # Normalize each feature
        means = np.nanmean(window, axis=0)
        stds = np.nanstd(window, axis=0) + 1e-8
        window = (window - means) / stds
        window = np.nan_to_num(window, 0.0)

        # Portfolio state features
        cash_ratio = self.cash / self.initial_capital
        position_ratio = (self.position * self.df["Close"].iloc[self.current_step - 1]) / self.initial_capital
        step_ratio = self.current_step / len(self.df)

        portfolio_features = np.full((self.window_size, 3), [cash_ratio, position_ratio, step_ratio], dtype=np.float32)
        obs = np.concatenate([window, portfolio_features], axis=1)
        return obs.astype(np.float32)

    def render(self, mode="human"):
        pct = (self.portfolio_value / self.initial_capital - 1) * 100
        logger.info(
            f"Step {self.current_step} | "
            f"Portfolio: {self.portfolio_value:.0f} HKD ({pct:+.2f}%) | "
            f"Position: {self.position} | Cash: {self.cash:.0f}"
        )

    def get_metrics(self) -> dict:
        """Compute episode performance metrics."""
        if not self.returns_history:
            return {}
        r = np.array(self.returns_history)
        total_return = (self.portfolio_value / self.initial_capital - 1) * 100
        sharpe = r.mean() / (r.std() + 1e-8) * np.sqrt(252)
        max_dd = self._max_drawdown()
        wins = [t for t in self.trade_history if t["pnl"] > 0]
        win_rate = len(wins) / len(self.trade_history) if self.trade_history else 0
        return {
            "total_return_pct": total_return,
            "sharpe_ratio": sharpe,
            "max_drawdown_pct": max_dd,
            "num_trades": len(self.trade_history),
            "win_rate": win_rate,
            "final_portfolio_hkd": self.portfolio_value,
        }

    def _max_drawdown(self) -> float:
        if not self.returns_history:
            return 0.0
        cumulative = np.cumprod(1 + np.array(self.returns_history))
        rolling_max = np.maximum.accumulate(cumulative)
        drawdowns = (cumulative - rolling_max) / rolling_max
        return float(drawdowns.min() * 100)
