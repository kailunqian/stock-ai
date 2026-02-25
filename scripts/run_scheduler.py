#!/usr/bin/env python3
"""
Trading scheduler - runs trading cycles during HK market hours.
This is the long-running job that powers the automated trading.
"""
import sys
import asyncio
import signal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from loguru import logger
import os


async def trading_cycle():
    """Execute one trading cycle."""
    try:
        from app.services.trading_service import TradingService
        svc = TradingService()
        if svc.connect():
            await svc.run_trading_cycle()
        else:
            logger.warning("Failed to connect to broker - skipping cycle")
    except Exception as e:
        logger.error(f"Trading cycle error: {e}")


async def main():
    scheduler = AsyncIOScheduler()

    # Every 5 minutes during market hours
    scheduler.add_job(
        trading_cycle,
        "cron",
        day_of_week="mon-fri",
        hour="1-8",          # UTC 1:30-8 = HK 9:30-16:00
        minute="*/5",
        id="trading_cycle",
    )

    # Daily report at market close (UTC 8:30 = HK 16:30)
    scheduler.add_job(
        daily_report,
        "cron",
        day_of_week="mon-fri",
        hour=8,
        minute=30,
        id="daily_report",
    )

    scheduler.start()
    logger.success("Trading scheduler started")
    logger.info("Running trading cycles every 5 min during HK market hours")

    # Keep running
    try:
        while True:
            await asyncio.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler shutting down...")
        scheduler.shutdown()


async def daily_report():
    """Send daily P&L summary via Telegram."""
    try:
        from app.services.trading_service import TradingService
        svc = TradingService()
        if svc.connect():
            status = svc.get_status()
            msg = (
                f"📊 Daily Report\n"
                f"P&L Today: HK${status['daily_pnl_hkd']:+,.0f}\n"
                f"Open Positions: {status['open_positions']}\n"
                f"Win Rate: {status['reflection_stats'].get('win_rate', 0):.1%}"
            )
            await send_telegram(msg)
    except Exception as e:
        logger.error(f"Daily report error: {e}")


async def send_telegram(msg: str):
    """Send Telegram notification."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    import httpx
    async with httpx.AsyncClient() as c:
        await c.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": msg},
        )


if __name__ == "__main__":
    asyncio.run(main())
