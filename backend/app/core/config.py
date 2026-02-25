from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Literal
import os


class Settings(BaseSettings):
    # App
    APP_ENV: Literal["development", "production"] = "development"
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = "postgresql://trader:password@localhost:5432/hkstock"
    REDIS_URL: str = "redis://localhost:6379"

    # Futu Securities
    FUTU_HOST: str = "127.0.0.1"
    FUTU_PORT: int = 11111
    FUTU_TRADE_PWD: str = ""
    FUTU_ACCOUNT_ID: str = ""
    FUTU_ENV: Literal["SIMULATE", "REAL"] = "SIMULATE"

    # Interactive Brokers
    IBKR_HOST: str = "127.0.0.1"
    IBKR_PORT: int = 7497
    IBKR_CLIENT_ID: int = 1

    # Market Data
    ALPHA_VANTAGE_KEY: str = ""
    POLYGON_KEY: str = ""

    # Google Cloud
    GCP_PROJECT_ID: str = ""
    GCP_REGION: str = "asia-east2"
    GCP_BIGQUERY_DATASET: str = "hkstock_data"

    # Risk Management
    MAX_POSITION_SIZE_HKD: float = 50000.0
    MAX_DAILY_LOSS_HKD: float = 10000.0
    MAX_PORTFOLIO_RISK_PCT: float = 0.02

    # Notifications
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def futu_is_live(self) -> bool:
        return self.FUTU_ENV == "REAL"


settings = Settings()
