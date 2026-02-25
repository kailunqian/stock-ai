from sqlalchemy import Column, String, Float, DateTime, Integer, Text, Enum, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import enum

Base = declarative_base()


class TradeDirection(str, enum.Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class TradeStatus(str, enum.Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False)      # e.g. "00700.HK"
    direction = Column(Enum(TradeDirection), nullable=False)
    status = Column(Enum(TradeStatus), default=TradeStatus.PENDING)

    # Entry
    entry_price = Column(Float)
    entry_quantity = Column(Integer)
    entry_time = Column(DateTime)

    # Exit
    exit_price = Column(Float)
    exit_time = Column(DateTime)

    # P&L
    realized_pnl = Column(Float, default=0.0)
    commission = Column(Float, default=0.0)

    # Strategy metadata
    strategy_name = Column(String(50))
    signal_strength = Column(Float)             # 0.0 - 1.0
    expected_profit_hkd = Column(Float)
    expected_return_pct = Column(Float)

    # Pre-trade justification (required before every trade)
    trade_reason = Column(Text)                 # Why entering this trade
    trade_steps = Column(Text)                  # Specific execution steps (JSON)
    stop_loss_price = Column(Float)
    take_profit_price = Column(Float)

    # Reflection (filled after close)
    reflection_notes = Column(Text)             # RL agent's post-trade analysis
    was_successful = Column(Boolean)
    mistake_category = Column(String(50))       # e.g. "TIMING", "STOP_LOSS", "OVERSIZE"

    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


class Portfolio(Base):
    __tablename__ = "portfolio_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_time = Column(DateTime, server_default=func.now())
    total_value_hkd = Column(Float)
    cash_hkd = Column(Float)
    positions_value_hkd = Column(Float)
    total_pnl_hkd = Column(Float)
    daily_pnl_hkd = Column(Float)
    win_rate = Column(Float)
    sharpe_ratio = Column(Float)
    max_drawdown = Column(Float)
