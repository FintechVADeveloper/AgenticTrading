"""Market data provider — fetches price data and technical indicators."""

import json
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import yfinance as yf

try:
    import ta
    TA_AVAILABLE = True
except ImportError:
    TA_AVAILABLE = False

from utils.logger import get_logger

logger = get_logger("data_provider")


def get_quote(symbol: str) -> dict:
    """Get current quote for a symbol."""
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.fast_info
        return {
            "symbol": symbol,
            "price": round(float(info.last_price), 4),
            "prev_close": round(float(info.previous_close), 4),
            "volume": int(info.three_month_average_volume or 0),
            "market_cap": getattr(info, "market_cap", None),
        }
    except Exception as exc:
        logger.warning("Quote failed for %s: %s", symbol, exc)
        return {"symbol": symbol, "error": str(exc)}


def get_ohlcv(symbol: str, period: str = "60d", interval: str = "1d") -> dict:
    """Fetch OHLCV bars and return as a JSON-serialisable dict."""
    try:
        df = yf.download(symbol, period=period, interval=interval, progress=False)
        if df.empty:
            return {"symbol": symbol, "error": "No data"}
        df.index = df.index.astype(str)
        return {
            "symbol": symbol,
            "period": period,
            "interval": interval,
            "bars": df.reset_index().rename(columns=str.lower).to_dict(orient="records"),
        }
    except Exception as exc:
        logger.warning("OHLCV failed for %s: %s", symbol, exc)
        return {"symbol": symbol, "error": str(exc)}


def get_technical_indicators(symbol: str, period: str = "90d") -> dict:
    """Compute a suite of technical indicators for a symbol."""
    try:
        df = yf.download(symbol, period=period, interval="1d", progress=False)
        if df.empty:
            return {"symbol": symbol, "error": "No data"}

        close = df["Close"].squeeze()
        high = df["High"].squeeze()
        low = df["Low"].squeeze()
        volume = df["Volume"].squeeze()

        result: dict = {"symbol": symbol, "computed_at": datetime.now().isoformat()}

        # Simple moving averages
        result["sma_20"] = round(float(close.rolling(20).mean().iloc[-1]), 4)
        result["sma_50"] = round(float(close.rolling(50).mean().iloc[-1]), 4)
        result["sma_200"] = round(float(close.rolling(200).mean().iloc[-1]), 4) if len(close) >= 200 else None

        # EMA
        result["ema_12"] = round(float(close.ewm(span=12).mean().iloc[-1]), 4)
        result["ema_26"] = round(float(close.ewm(span=26).mean().iloc[-1]), 4)

        # MACD
        macd = close.ewm(span=12).mean() - close.ewm(span=26).mean()
        signal = macd.ewm(span=9).mean()
        result["macd"] = round(float(macd.iloc[-1]), 4)
        result["macd_signal"] = round(float(signal.iloc[-1]), 4)
        result["macd_histogram"] = round(float((macd - signal).iloc[-1]), 4)

        # RSI
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        result["rsi_14"] = round(float(rsi.iloc[-1]), 2)

        # Bollinger Bands
        mid = close.rolling(20).mean()
        std = close.rolling(20).std()
        result["bb_upper"] = round(float((mid + 2 * std).iloc[-1]), 4)
        result["bb_mid"] = round(float(mid.iloc[-1]), 4)
        result["bb_lower"] = round(float((mid - 2 * std).iloc[-1]), 4)
        result["bb_pct"] = round(float(((close.iloc[-1] - (mid - 2*std).iloc[-1]) / (4 * std.iloc[-1]))), 4)

        # ATR
        tr = pd.concat([
            high - low,
            (high - close.shift()).abs(),
            (low - close.shift()).abs()
        ], axis=1).max(axis=1)
        result["atr_14"] = round(float(tr.rolling(14).mean().iloc[-1]), 4)

        # Volume analysis
        result["volume_sma_20"] = round(float(volume.rolling(20).mean().iloc[-1]), 0)
        result["volume_ratio"] = round(float(volume.iloc[-1] / volume.rolling(20).mean().iloc[-1]), 2)

        # Price momentum
        result["momentum_5d"] = round(float((close.iloc[-1] / close.iloc[-6] - 1) * 100), 2)
        result["momentum_20d"] = round(float((close.iloc[-1] / close.iloc[-21] - 1) * 100), 2) if len(close) > 21 else None

        # Current price info
        result["current_price"] = round(float(close.iloc[-1]), 4)
        result["prev_close"] = round(float(close.iloc[-2]), 4)
        result["day_change_pct"] = round(float((close.iloc[-1] / close.iloc[-2] - 1) * 100), 2)

        # 52-week high/low
        if len(close) >= 252:
            result["week52_high"] = round(float(close.rolling(252).max().iloc[-1]), 4)
            result["week52_low"] = round(float(close.rolling(252).min().iloc[-1]), 4)

        return result

    except Exception as exc:
        logger.warning("Indicators failed for %s: %s", symbol, exc)
        return {"symbol": symbol, "error": str(exc)}


def get_options_chain(symbol: str) -> dict:
    """Fetch options chain summary for nearest expiration."""
    try:
        ticker = yf.Ticker(symbol)
        expirations = ticker.options
        if not expirations:
            return {"symbol": symbol, "error": "No options available"}

        # Get nearest expiry
        exp = expirations[0]
        chain = ticker.option_chain(exp)

        calls_df = chain.calls.head(10)[["strike", "lastPrice", "bid", "ask", "volume", "impliedVolatility", "inTheMoney"]]
        puts_df = chain.puts.head(10)[["strike", "lastPrice", "bid", "ask", "volume", "impliedVolatility", "inTheMoney"]]

        return {
            "symbol": symbol,
            "expiration": exp,
            "calls": calls_df.to_dict(orient="records"),
            "puts": puts_df.to_dict(orient="records"),
        }
    except Exception as exc:
        logger.warning("Options chain failed for %s: %s", symbol, exc)
        return {"symbol": symbol, "error": str(exc)}


def get_market_conditions() -> dict:
    """Assess overall market conditions using SPY, VIX, and sector ETFs."""
    try:
        # VIX
        vix_data = yf.download("^VIX", period="5d", interval="1d", progress=False)
        vix = float(vix_data["Close"].iloc[-1]) if not vix_data.empty else None

        # SPY trend
        spy_data = yf.download("SPY", period="30d", interval="1d", progress=False)
        spy_close = spy_data["Close"].squeeze()
        spy_sma20 = float(spy_close.rolling(20).mean().iloc[-1])
        spy_price = float(spy_close.iloc[-1])
        spy_momentum = float((spy_price / float(spy_close.iloc[-6]) - 1) * 100)

        # Determine regime
        if vix is not None:
            if vix < 15:
                regime = "low_volatility_bull"
            elif vix < 20:
                regime = "normal"
            elif vix < 30:
                regime = "elevated_volatility"
            else:
                regime = "high_volatility_fear"
        else:
            regime = "unknown"

        trend = "bullish" if spy_price > spy_sma20 else "bearish"

        return {
            "timestamp": datetime.now().isoformat(),
            "vix": round(vix, 2) if vix else None,
            "spy_price": round(spy_price, 2),
            "spy_sma20": round(spy_sma20, 2),
            "spy_above_sma20": spy_price > spy_sma20,
            "spy_5d_momentum": round(spy_momentum, 2),
            "market_trend": trend,
            "volatility_regime": regime,
            "recommended_risk_multiplier": _risk_multiplier(regime),
        }
    except Exception as exc:
        logger.warning("Market conditions check failed: %s", exc)
        return {"error": str(exc)}


def _risk_multiplier(regime: str) -> float:
    return {
        "low_volatility_bull": 1.0,
        "normal": 0.8,
        "elevated_volatility": 0.5,
        "high_volatility_fear": 0.25,
        "unknown": 0.5,
    }.get(regime, 0.5)
