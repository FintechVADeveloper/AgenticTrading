"""Agent status and signal endpoints."""

from fastapi import APIRouter
from utils.state_manager import get_daily_state
import config

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("")
def get_agents():
    """Return all strategy agents and today's signal summary."""
    state = get_daily_state()
    signals = state.get("agent_signals", {})
    allocations = state.get("agent_allocations", {})
    return {
        "agents": [
            {
                "name": name,
                "description": _descriptions.get(name, ""),
                "allocation": allocations.get(name, 0.25),
                "signal_count": len(signals.get(name, [])),
                "latest_signal": signals.get(name, [{}])[-1] if signals.get(name) else None,
            }
            for name in config.STRATEGY_AGENTS
        ]
    }


@router.get("/{agent_name}/signals")
def get_agent_signals(agent_name: str):
    state = get_daily_state()
    return state.get("agent_signals", {}).get(agent_name, [])


_descriptions = {
    "momentum": "Trend-following — RSI, MACD, SMA cross",
    "mean_reversion": "Counter-trend — Bollinger Bands, RSI extremes",
    "breakout": "Range expansion — volume-confirmed breakouts",
    "options": "Leveraged directional — calls, puts, spreads",
}
