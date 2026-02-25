"""
FastAPI Backend - Main application entry point.
Serves REST API for the React dashboard.
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import asyncio

from app.core.config import settings
from app.api.routes import trades, portfolio, signals, analytics, backtest


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    logger.info(f"Starting HK Stock AI | ENV={settings.APP_ENV}")
    yield
    logger.info("Shutdown complete")


app = FastAPI(
    title="HK Stock AI Trading System",
    description="Autonomous AI trading system for Hong Kong stocks",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://your-domain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(trades.router, prefix="/api/trades", tags=["Trades"])
app.include_router(portfolio.router, prefix="/api/portfolio", tags=["Portfolio"])
app.include_router(signals.router, prefix="/api/signals", tags=["Signals"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["Backtest"])


@app.get("/api/health")
async def health():
    return {"status": "ok", "env": settings.APP_ENV}


@app.get("/api/status")
async def status():
    """Get trading system status."""
    from app.services.trading_service import TradingService
    svc = TradingService()
    return svc.get_status()
