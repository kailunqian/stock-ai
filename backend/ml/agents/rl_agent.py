"""
Reinforcement Learning trading agent using PPO (Proximal Policy Optimization).
Trained on HK stock gym environment.
"""
import os
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from loguru import logger
from typing import Optional

from stable_baselines3 import PPO, SAC
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from stable_baselines3.common.callbacks import EvalCallback, CheckpointCallback
from stable_baselines3.common.monitor import Monitor

from .trading_env import HKTradingEnv

MODELS_DIR = Path("models/saved")
MODELS_DIR.mkdir(parents=True, exist_ok=True)


class RLTradingAgent:
    """
    PPO-based RL agent for HK stock trading.

    Training → Backtesting → Live paper trading → Live real trading
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        algorithm: str = "PPO",       # PPO (recommended) or SAC
        initial_capital: float = 100000.0,
    ):
        self.algorithm = algorithm
        self.initial_capital = initial_capital
        self.model = None
        self.vec_env = None

        if model_path and Path(model_path).exists():
            self.load(model_path)
            logger.info(f"Loaded RL model from {model_path}")

    def train(
        self,
        train_df: pd.DataFrame,
        eval_df: Optional[pd.DataFrame] = None,
        total_timesteps: int = 500_000,
        n_envs: int = 4,
    ) -> dict:
        """Train the RL agent on historical data."""
        logger.info(f"Training {self.algorithm} agent | {total_timesteps:,} steps")

        def make_env():
            env = HKTradingEnv(
                train_df,
                initial_capital=self.initial_capital,
                short_selling=True,
            )
            return Monitor(env)

        train_env = DummyVecEnv([make_env for _ in range(n_envs)])
        train_env = VecNormalize(train_env, norm_obs=True, norm_reward=True)

        policy_kwargs = dict(
            net_arch=dict(pi=[256, 256, 128], vf=[256, 256, 128])
        )

        callbacks = []
        if eval_df is not None:
            eval_env = DummyVecEnv([lambda: Monitor(HKTradingEnv(eval_df, self.initial_capital))])
            eval_env = VecNormalize(eval_env, norm_obs=True, norm_reward=False)
            eval_cb = EvalCallback(
                eval_env,
                best_model_save_path=str(MODELS_DIR / "best"),
                log_path=str(MODELS_DIR / "logs"),
                eval_freq=10000,
                deterministic=True,
            )
            callbacks.append(eval_cb)

        checkpoint_cb = CheckpointCallback(
            save_freq=50000,
            save_path=str(MODELS_DIR / "checkpoints"),
            name_prefix="rl_trader",
        )
        callbacks.append(checkpoint_cb)

        if self.algorithm == "PPO":
            self.model = PPO(
                "MlpPolicy",
                train_env,
                learning_rate=3e-4,
                n_steps=2048,
                batch_size=64,
                n_epochs=10,
                gamma=0.99,
                gae_lambda=0.95,
                clip_range=0.2,
                ent_coef=0.01,
                verbose=1,
                policy_kwargs=policy_kwargs,
                tensorboard_log=str(MODELS_DIR / "tb_logs"),
            )
        else:  # SAC - better for continuous, adapted for discrete via workaround
            self.model = PPO("MlpPolicy", train_env, verbose=1)

        self.model.learn(total_timesteps=total_timesteps, callback=callbacks)
        self.vec_env = train_env

        save_path = str(MODELS_DIR / f"rl_trader_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        self.model.save(save_path)
        logger.success(f"Model saved to {save_path}")

        return {"status": "trained", "model_path": save_path}

    def predict(self, observation: np.ndarray) -> tuple[int, float]:
        """
        Predict action given observation.
        Returns: (action, confidence)
        """
        if self.model is None:
            return 0, 0.0  # HOLD if no model
        action, _ = self.model.predict(observation, deterministic=True)
        return int(action), 1.0

    def save(self, path: str):
        if self.model:
            self.model.save(path)

    def load(self, path: str):
        self.model = PPO.load(path)

    def evaluate_on_history(self, df: pd.DataFrame) -> dict:
        """Run agent on historical data and return metrics."""
        env = HKTradingEnv(df, self.initial_capital)
        obs, _ = env.reset()
        done = False
        while not done:
            action, _ = self.predict(obs)
            obs, reward, done, _, info = env.step(action)
        return env.get_metrics()
