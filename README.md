# HK Stock AI Trading System 香港股票AI交易系统

An AI-powered autonomous trading system for Hong Kong stock market (HKEX), featuring reinforcement learning, multi-strategy execution, backtesting, and a real-time dashboard.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        DATA LAYER                               │
│  Yahoo Finance │ HKEX OpenAPI │ Futu Data Feed │ Paid Sources   │
└────────────────────────┬────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                      BACKEND (FastAPI / Python)                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  ML Engine   │  │  Strategies  │  │  Trade Reflection    │  │
│  │  RL Agent    │  │  Momentum    │  │  (RL Retrospective)  │  │
│  │  (PPO/SAC)   │  │  MeanRevert  │  │  Loss Analysis       │  │
│  │              │  │  Short Sell  │  │                      │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  Broker API  │  │  Backtest    │  │  Risk Manager        │  │
│  │  Futu/IBKR   │  │  Engine      │  │  Position Sizing     │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
└────────────────────────┬────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                    GOOGLE CLOUD INFRA                            │
│  Cloud Run │ Cloud Scheduler │ BigQuery │ Secret Manager         │
└────────────────────────┬────────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────────┐
│                  FRONTEND (React + TypeScript)                   │
│  Dashboard │ P&L Charts │ Trade History │ Strategy Monitor       │
└─────────────────────────────────────────────────────────────────┘
```

## Core Features

| Feature | Status | Description |
|---------|--------|-------------|
| Real-time HK market data | ✅ | Yahoo Finance + Futu API |
| Reinforcement Learning agent | ✅ | PPO / SAC with gym env |
| Multi-strategy trading | ✅ | Momentum, Mean Reversion, Short Sell |
| Trade reflection module | ✅ | RL retrospective on losses |
| Backtesting engine | ✅ | Historical simulation with metrics |
| Futu broker integration | ✅ | Hong Kong account ready |
| IBKR broker integration | ✅ | Alternative broker |
| Trade justification | ✅ | Reason + steps + expected profit before every trade |
| Dashboard UI | ✅ | P&L charts, trade table, portfolio view |
| Google Cloud deployment | ✅ | Cloud Run + Scheduler + BigQuery |
| Secret management | ✅ | GitHub Secrets + GCloud Secret Manager |
| Windows compatible | ✅ | Docker + VSCode |

## Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy
- **ML/RL**: Stable-Baselines3, PyTorch, OpenAI Gym
- **Broker**: Futu OpenAPI (富途证券), Interactive Brokers (IBKR)
- **Data**: yfinance, pandas, ta-lib
- **Frontend**: React 18, TypeScript, Recharts, TailwindCSS
- **Database**: PostgreSQL (local) / BigQuery (cloud)
- **Infra**: Docker, Google Cloud Run, GitHub Actions
- **Secrets**: GitHub Encrypted Secrets + GCloud Secret Manager

## Quick Start (Windows)

### Prerequisites
- [Docker Desktop](https://docs.docker.com/desktop/install/windows-install/)
- [VSCode](https://code.visualstudio.com/) with Python + ESLint extensions
- [Git](https://git-scm.com/download/win)

### Setup
```bash
# Clone repo
git clone https://github.com/YOUR_USERNAME/hk-stock-ai.git
cd hk-stock-ai

# Copy environment template (NEVER commit .env)
cp .env.example .env
# Edit .env with your API keys (see docs/setup.md)

# Start all services
docker-compose up -d

# Run backtest first to validate strategies
python scripts/run_backtest.py --year 2024

# Open UI
open http://localhost:3000
```

## Broker Setup (Hong Kong)

### Futu Securities (富途证券) - Recommended
1. Open account at [www.futunn.com](https://www.futunn.com)
2. Download Futu OpenD (local gateway)
3. Apply for API access in Futu settings
4. Set `FUTU_HOST`, `FUTU_PORT`, `FUTU_TRADE_PWD` in `.env`

### Interactive Brokers (Alternative)
1. Open account at [www.interactivebrokers.com.hk](https://www.interactivebrokers.com.hk)
2. Enable API in TWS settings
3. Set `IBKR_HOST`, `IBKR_PORT` in `.env`

## Security Model

```
Public Repo (this)          Private / Secret Storage
├── Source code             ├── GitHub Encrypted Secrets
├── Docker configs          ├── GCloud Secret Manager
├── CI/CD pipelines         ├── .env (local only, gitignored)
└── README / docs           └── Broker credentials
```

**NEVER** commit `.env`, API keys, or credentials to this repo.

## Disclaimer

This software is for educational and research purposes. Trading involves significant risk of loss. Past performance does not guarantee future results. Always verify trades manually in early stages.
