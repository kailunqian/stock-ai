"""
Hong Kong market data collector.
Supports: Yahoo Finance (free), Futu data feed, HKEX
"""
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
from loguru import logger
import ta


# Major HK stock universe
HK_UNIVERSE = {
    # HSI Blue Chips
    "00700.HK": "Tencent",
    "09988.HK": "Alibaba",
    "00941.HK": "China Mobile",
    "01299.HK": "AIA",
    "02318.HK": "Ping An",
    "00005.HK": "HSBC",
    "00939.HK": "CCB",
    "01398.HK": "ICBC",
    "03988.HK": "Bank of China",
    "00388.HK": "HKEX",
    "01810.HK": "Xiaomi",
    "09618.HK": "JD.com",
    "09999.HK": "NetEase",
    "02020.HK": "ANTA Sports",
    "00175.HK": "Geely",
    "01177.HK": "Sino Biopharma",
    "00011.HK": "Hang Seng Bank",
    "00016.HK": "Sun Hung Kai",
    "00001.HK": "CKH Holdings",
    "02382.HK": "Sunny Optical",
    # ETFs
    "02800.HK": "Tracker Fund (HSI ETF)",
    "02823.HK": "iShares A50 ETF",
}


class HKDataCollector:
    """Collect and process HK market data."""

    def __init__(self):
        self.cache: dict[str, pd.DataFrame] = {}

    def get_ohlcv(
        self,
        symbol: str,
        period: str = "1y",
        interval: str = "1d",
        use_cache: bool = True,
    ) -> pd.DataFrame:
        """
        Fetch OHLCV data with technical indicators.

        Args:
            symbol: HK stock symbol e.g. "00700.HK"
            period: "1d","5d","1mo","3mo","6mo","1y","2y","5y","10y","ytd","max"
            interval: "1m","2m","5m","15m","30m","60m","90m","1h","1d","5d","1wk","1mo"
        """
        cache_key = f"{symbol}_{period}_{interval}"
        if use_cache and cache_key in self.cache:
            return self.cache[cache_key]

        logger.info(f"Fetching {symbol} | period={period} interval={interval}")
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)

        if df.empty:
            logger.warning(f"No data returned for {symbol}")
            return pd.DataFrame()

        df = self._add_indicators(df)
        self.cache[cache_key] = df
        return df

    def get_batch(
        self,
        symbols: list[str],
        period: str = "1y",
        interval: str = "1d",
    ) -> dict[str, pd.DataFrame]:
        """Fetch multiple symbols."""
        results = {}
        for sym in symbols:
            try:
                results[sym] = self.get_ohlcv(sym, period, interval)
            except Exception as e:
                logger.error(f"Failed to fetch {sym}: {e}")
        return results

    def get_realtime_quote(self, symbol: str) -> dict:
        """Get real-time quote snapshot."""
        ticker = yf.Ticker(symbol)
        info = ticker.fast_info
        return {
            "symbol": symbol,
            "price": getattr(info, "last_price", None),
            "volume": getattr(info, "last_volume", None),
            "market_cap": getattr(info, "market_cap", None),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def get_hsi_constituents_data(self, period: str = "1y") -> dict[str, pd.DataFrame]:
        """Fetch all HSI blue chip stocks."""
        return self.get_batch(list(HK_UNIVERSE.keys()), period=period)

    def _add_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators to OHLCV dataframe."""
        if len(df) < 20:
            return df

        close = df["Close"]
        high = df["High"]
        low = df["Low"]
        volume = df["Volume"]

        # --- Trend ---
        df["SMA_20"] = ta.trend.sma_indicator(close, window=20)
        df["SMA_50"] = ta.trend.sma_indicator(close, window=50)
        df["EMA_12"] = ta.trend.ema_indicator(close, window=12)
        df["EMA_26"] = ta.trend.ema_indicator(close, window=26)

        # MACD
        macd = ta.trend.MACD(close)
        df["MACD"] = macd.macd()
        df["MACD_signal"] = macd.macd_signal()
        df["MACD_hist"] = macd.macd_diff()

        # --- Momentum ---
        df["RSI_14"] = ta.momentum.rsi(close, window=14)
        df["Stoch_K"] = ta.momentum.stoch(high, low, close)
        df["Stoch_D"] = ta.momentum.stoch_signal(high, low, close)

        # --- Volatility ---
        bb = ta.volatility.BollingerBands(close)
        df["BB_upper"] = bb.bollinger_hband()
        df["BB_mid"] = bb.bollinger_mavg()
        df["BB_lower"] = bb.bollinger_lband()
        df["ATR_14"] = ta.volatility.average_true_range(high, low, close)

        # --- Volume ---
        df["OBV"] = ta.volume.on_balance_volume(close, volume)
        df["VWAP"] = (volume * (high + low + close) / 3).cumsum() / volume.cumsum()

        # --- Derived features ---
        df["Returns"] = close.pct_change()
        df["Log_Returns"] = np.log(close / close.shift(1))
        df["Volatility_20"] = df["Returns"].rolling(20).std() * np.sqrt(252)
        df["Price_vs_SMA20"] = (close - df["SMA_20"]) / df["SMA_20"]

        return df.dropna()

    def get_market_breadth(self) -> dict:
        """Calculate HSI market breadth indicators."""
        data = self.get_hsi_constituents_data(period="5d")
        advancing = 0
        declining = 0
        for sym, df in data.items():
            if len(df) >= 2:
                if df["Close"].iloc[-1] > df["Close"].iloc[-2]:
                    advancing += 1
                else:
                    declining += 1
        total = advancing + declining
        return {
            "advancing": advancing,
            "declining": declining,
            "advance_decline_ratio": advancing / total if total > 0 else 0.5,
            "market_sentiment": "BULLISH" if advancing > declining else "BEARISH",
        }
