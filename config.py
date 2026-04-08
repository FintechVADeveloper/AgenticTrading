"""Central configuration for the AgenticTrading system."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# --- Paths ---
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
TRADES_DIR = DATA_DIR / "trades"
REPORTS_DIR = DATA_DIR / "reports"
LEARNING_DIR = DATA_DIR / "learning"

for d in [TRADES_DIR, REPORTS_DIR, LEARNING_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# --- Anthropic ---
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = "claude-opus-4-6"

# --- Alpaca ---
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_BASE_URL = os.getenv("ALPACA_BASE_URL", "https://paper-api.alpaca.markets")

# --- Trading Parameters ---
MAX_DAILY_TRADES = int(os.getenv("MAX_DAILY_TRADES", "50"))
MAX_POSITION_SIZE_PCT = float(os.getenv("MAX_POSITION_SIZE_PCT", "0.05"))
MAX_TOTAL_EXPOSURE_PCT = float(os.getenv("MAX_TOTAL_EXPOSURE_PCT", "0.80"))
CLOSE_POSITIONS_MINUTES_BEFORE = int(os.getenv("CLOSE_POSITIONS_MINUTES_BEFORE", "15"))

# --- Market Schedule (ET) ---
MARKET_OPEN_HOUR = 9
MARKET_OPEN_MINUTE = 30
MARKET_CLOSE_HOUR = 16
MARKET_CLOSE_MINUTE = 0

# --- Strategy Agents ---
STRATEGY_AGENTS = [
    "momentum",
    "prediction",
]

# --- Agent Control Defaults ---
AGENT_CONTROL_DEFAULTS = {
    "global_enabled": True,
    "agents": {
        "momentum": {
            "enabled": True,
            "daily_notional_limit": float(os.getenv("MOMENTUM_DAILY_NOTIONAL_LIMIT", "25000")),
            "daily_profit_target": float(os.getenv("MOMENTUM_DAILY_PROFIT_TARGET", "1200")),
            "daily_loss_limit": float(os.getenv("MOMENTUM_DAILY_LOSS_LIMIT", "800")),
        },
        "prediction": {
            "enabled": True,
            "daily_notional_limit": float(os.getenv("PREDICTION_DAILY_NOTIONAL_LIMIT", "10000")),
            "daily_profit_target": float(os.getenv("PREDICTION_DAILY_PROFIT_TARGET", "600")),
            "daily_loss_limit": float(os.getenv("PREDICTION_DAILY_LOSS_LIMIT", "400")),
        },
    },
}

# --- Watchlist: symbols each agent will analyze ---
DEFAULT_WATCHLIST = [
    # Large-cap stocks
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA",
    # ETFs
    "SPY", "QQQ", "IWM", "XLF", "XLE", "GLD",
    # Volatility
    "VXX",
]
