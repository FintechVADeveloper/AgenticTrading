"""Agent status and signal endpoints."""

from fastapi import APIRouter
from utils.control_manager import get_control_state
from utils.state_manager import get_daily_state
import config

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("")
def get_agents():
    """Return all strategy agents and today's signal summary."""
    state = get_daily_state()
    control_state = get_control_state()
    signals = state.get("agent_signals", {})
    allocations = state.get("agent_allocations", {})
    runtime = state.get("agent_runtime", {})
    controls = control_state.get("agents", {})
    return {
        "agents": [
            {
                "name": name,
                "description": _descriptions.get(name, ""),
                "allocation": allocations.get(name, 0.25),
                "signal_count": len(signals.get(name, [])),
                "latest_signal": signals.get(name, [{}])[-1] if signals.get(name) else None,
                "enabled": bool(controls.get(name, {}).get("enabled", True)),
                "daily_notional_limit": float(controls.get(name, {}).get("daily_notional_limit", 0.0)),
                "daily_profit_target": float(controls.get(name, {}).get("daily_profit_target", 0.0)),
                "daily_loss_limit": float(controls.get(name, {}).get("daily_loss_limit", 0.0)),
                "today_notional": float(state.get("agent_notional", {}).get(name, 0.0)),
                "today_pnl": float(state.get("agent_pnl", {}).get(name, 0.0)),
                "stopped": bool(runtime.get(name, {}).get("stopped", False)),
                "stop_reason": runtime.get(name, {}).get("reason", ""),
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
    "prediction": "Event contracts — weather, sports, and politics markets",
}
