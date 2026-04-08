"""Control endpoints for enabling/disabling agents and setting limits."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException

import config
import utils.event_bus as bus
from utils.control_manager import get_control_state, set_agent_enabled, update_control_state
from utils.state_manager import get_daily_state

router = APIRouter(prefix="/api/control", tags=["control"])


@router.get("/settings")
def get_settings():
    state = get_control_state()
    daily = get_daily_state()
    return {
        "global_enabled": state.get("global_enabled", True),
        "agents": {
            agent: {
                **state.get("agents", {}).get(agent, {}),
                "runtime": daily.get("agent_runtime", {}).get(agent, {"stopped": False, "reason": ""}),
                "today_notional": float(daily.get("agent_notional", {}).get(agent, 0.0)),
                "today_pnl": float(daily.get("agent_pnl", {}).get(agent, 0.0)),
            }
            for agent in config.STRATEGY_AGENTS
        },
        "updated_at": state.get("updated_at"),
    }


@router.put("/settings")
def update_settings(payload: dict[str, Any]):
    updated = update_control_state(payload)
    bus.publish("agent_status_changed", {"source": "settings_update", "settings": updated}, agent="control")
    return {"ok": True, "settings": updated}


@router.post("/agents/{agent_name}/toggle")
def toggle_agent(agent_name: str, payload: dict[str, Any]):
    if agent_name not in config.STRATEGY_AGENTS:
        raise HTTPException(status_code=404, detail=f"Unknown agent: {agent_name}")
    enabled = bool(payload.get("enabled", True))
    settings = set_agent_enabled(agent_name, enabled)
    bus.publish(
        "agent_status_changed",
        {"agent": agent_name, "enabled": enabled, "settings": settings.get("agents", {}).get(agent_name, {})},
        agent="control",
    )
    return {"ok": True, "agent": agent_name, "enabled": enabled, "settings": settings.get("agents", {}).get(agent_name, {})}
