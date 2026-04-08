"""Prediction-market data provider.

This module currently provides a simulation-friendly market feed that is
structured to be replaceable with real venue APIs (Kalshi/Polymarket/etc.).
"""

from __future__ import annotations

import hashlib
import random
from datetime import datetime

from utils.logger import get_logger

logger = get_logger("prediction_data")

_MARKETS = [
    {
        "market_id": "weather_nyc_rain_tomorrow",
        "title": "Will NYC record measurable rain tomorrow?",
        "category": "weather",
        "outcomes": ["YES", "NO"],
        "close_time": "2026-12-31T23:00:00Z",
    },
    {
        "market_id": "sports_nba_knicks_win_next",
        "title": "Will Knicks win their next game?",
        "category": "sports",
        "outcomes": ["YES", "NO"],
        "close_time": "2026-12-31T23:00:00Z",
    },
    {
        "market_id": "politics_us_bill_passes",
        "title": "Will the tracked U.S. bill pass this session?",
        "category": "politics",
        "outcomes": ["YES", "NO"],
        "close_time": "2026-12-31T23:00:00Z",
    },
]


def get_prediction_markets(category: str | None = None) -> dict:
    markets = [m for m in _MARKETS if not category or m["category"] == category]
    enriched = [{**m, **get_prediction_quote(m["market_id"])} for m in markets]
    return {"timestamp": datetime.utcnow().isoformat(), "markets": enriched}


def get_prediction_quote(market_id: str) -> dict:
    seed = int(hashlib.sha256(f"{market_id}-{datetime.utcnow().hour}".encode()).hexdigest(), 16) % (10**8)
    rng = random.Random(seed)
    yes_price = round(min(max(0.1, rng.uniform(0.25, 0.75)), 0.9), 3)
    no_price = round(1.0 - yes_price, 3)
    spread = round(rng.uniform(0.01, 0.04), 3)
    return {
        "market_id": market_id,
        "yes_price": yes_price,
        "no_price": no_price,
        "spread": spread,
        "last_updated": datetime.utcnow().isoformat(),
    }
