"""
Futu Securities (富途证券) broker integration.
Requires Futu OpenD running locally: https://openapi.futunn.com/

Steps to use:
1. Open Futu account at futunn.com
2. Download & run Futu OpenD on your Windows machine
3. Apply for API access in Futu app settings
4. Set FUTU_ENV=SIMULATE for paper trading first
"""
from loguru import logger
from typing import Optional
from dataclasses import dataclass
from datetime import datetime
import os

try:
    import futu as ft
    FUTU_AVAILABLE = True
except ImportError:
    FUTU_AVAILABLE = False
    logger.warning("futu-api not installed. Run: pip install futu-api")


@dataclass
class OrderResult:
    success: bool
    order_id: str
    symbol: str
    direction: str
    quantity: int
    price: float
    status: str
    message: str = ""


@dataclass
class Position:
    symbol: str
    quantity: int
    avg_cost: float
    market_price: float
    unrealized_pnl: float
    market_value: float


class FutuBroker:
    """
    Futu Securities broker for HK stocks.
    Supports both SIMULATE (paper) and REAL trading.
    """

    def __init__(self, host: str, port: int, trade_pwd: str, env: str = "SIMULATE"):
        self.host = host
        self.port = port
        self.trade_pwd = trade_pwd
        self.env = ft.TrdEnv.SIMULATE if env == "SIMULATE" else ft.TrdEnv.REAL
        self.market = ft.TrdMarket.HK

        self._quote_ctx: Optional[object] = None
        self._trade_ctx: Optional[object] = None
        self._connected = False

        if not FUTU_AVAILABLE:
            raise RuntimeError("futu-api package required. pip install futu-api")

    def connect(self) -> bool:
        """Connect to Futu OpenD."""
        try:
            self._quote_ctx = ft.OpenQuoteContext(host=self.host, port=self.port)
            self._trade_ctx = ft.OpenHKTradeContext(host=self.host, port=self.port)

            ret, data = self._trade_ctx.unlock_trade(password=self.trade_pwd)
            if ret != ft.RET_OK:
                logger.error(f"Failed to unlock trade: {data}")
                return False

            self._connected = True
            env_str = "SIMULATE" if self.env == ft.TrdEnv.SIMULATE else "REAL"
            logger.info(f"Futu broker connected [{env_str} mode]")
            return True

        except Exception as e:
            logger.error(f"Futu connection failed: {e}")
            return False

    def disconnect(self):
        if self._quote_ctx:
            self._quote_ctx.close()
        if self._trade_ctx:
            self._trade_ctx.close()
        self._connected = False

    def get_quote(self, symbol: str) -> Optional[dict]:
        """Get real-time quote from Futu."""
        if not self._connected:
            return None
        ret, data = self._quote_ctx.get_stock_quote([symbol])
        if ret != ft.RET_OK:
            logger.error(f"Quote error for {symbol}: {data}")
            return None
        row = data.iloc[0]
        return {
            "symbol": symbol,
            "price": float(row["last_price"]),
            "bid": float(row["bid_price"]),
            "ask": float(row["ask_price"]),
            "volume": int(row["volume"]),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def place_order(
        self,
        symbol: str,
        quantity: int,
        price: float,
        direction: str,           # "BUY" or "SELL"
        order_type: str = "LIMIT",
        reason: str = "",
    ) -> OrderResult:
        """
        Place an order. Logs pre-trade justification.

        IMPORTANT: Always provide `reason` - required before every trade.
        """
        if not self._connected:
            return OrderResult(False, "", symbol, direction, quantity, price, "ERROR", "Not connected")

        if not reason:
            logger.warning("No trade reason provided - this is required!")

        logger.info(f"ORDER | {direction} {quantity}x {symbol} @ {price:.2f} HKD")
        logger.info(f"REASON: {reason}")

        trd_side = ft.TrdSide.BUY if direction == "BUY" else ft.TrdSide.SELL
        price_type = ft.OrderType.NORMAL if order_type == "LIMIT" else ft.OrderType.MARKET

        ret, data = self._trade_ctx.place_order(
            price=price,
            qty=quantity,
            code=symbol,
            trd_side=trd_side,
            order_type=price_type,
            trd_env=self.env,
        )

        if ret != ft.RET_OK:
            logger.error(f"Order failed: {data}")
            return OrderResult(False, "", symbol, direction, quantity, price, "ERROR", str(data))

        order_id = str(data["order_id"].iloc[0])
        logger.success(f"Order placed | ID: {order_id}")
        return OrderResult(True, order_id, symbol, direction, quantity, price, "SUBMITTED")

    def get_positions(self) -> list[Position]:
        """Get current open positions."""
        if not self._connected:
            return []
        ret, data = self._trade_ctx.position_list_query(trd_env=self.env)
        if ret != ft.RET_OK:
            return []
        positions = []
        for _, row in data.iterrows():
            positions.append(Position(
                symbol=str(row["code"]),
                quantity=int(row["qty"]),
                avg_cost=float(row["cost_price"]),
                market_price=float(row["market_val"]) / max(int(row["qty"]), 1),
                unrealized_pnl=float(row["pl_val"]),
                market_value=float(row["market_val"]),
            ))
        return positions

    def get_account_info(self) -> dict:
        """Get account balance and info."""
        if not self._connected:
            return {}
        ret, data = self._trade_ctx.accinfo_query(trd_env=self.env)
        if ret != ft.RET_OK:
            return {}
        row = data.iloc[0]
        return {
            "cash_hkd": float(row["cash"]),
            "total_assets_hkd": float(row["total_assets"]),
            "market_value_hkd": float(row["market_val"]),
            "unrealized_pnl": float(row["unrealized_pl"]),
        }

    def cancel_order(self, order_id: str) -> bool:
        """Cancel a pending order."""
        ret, data = self._trade_ctx.modify_order(
            modify_order_op=ft.ModifyOrderOp.CANCEL,
            order_id=order_id,
            qty=0,
            price=0,
            trd_env=self.env,
        )
        return ret == ft.RET_OK
