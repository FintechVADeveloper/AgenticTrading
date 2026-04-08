"""Risk control checks for per-agent trading limits."""

from __future__ import annotations

from typing import Tuple

import utils.event_bus as bus
from utils.control_manager import get_control_state, get_agent_controls
from utils.state_manager import get_daily_state, set_agent_halt


def can_agent_trade(agent_name: str, order_notional: float = 0.0) -> Tuple[bool, str]:
    controls = get_control_state()
    if not controls.get("global_enabled", True):
        return False, "Global trading is disabled"

    agent_ctrl = get_agent_controls(agent_name)
    if not agent_ctrl.get("enabled", True):
        return False, f"{agent_name} agent disabled"

    daily = get_daily_state()
    runtime = daily.get("agent_runtime", {}).get(agent_name, {})
    if runtime.get("stopped"):
        return False, runtime.get("reason", "Agent stopped for day")

    used_notional = float(daily.get("agent_notional", {}).get(agent_name, 0.0))
    notional_limit = float(agent_ctrl.get("daily_notional_limit", 0.0) or 0.0)
    if notional_limit > 0 and (used_notional + float(order_notional)) > notional_limit:
        reason = f"Daily notional limit reached (${notional_limit:,.0f})"
        set_agent_halt(agent_name, stopped=True, reason=reason)
        bus.publish("risk_stop_triggered", {"agent": agent_name, "reason": reason, "limit_type": "notional"}, agent="risk")
        return False, reason

    pnl = float(daily.get("agent_pnl", {}).get(agent_name, 0.0))
    profit_target = float(agent_ctrl.get("daily_profit_target", 0.0) or 0.0)
    if profit_target > 0 and pnl >= profit_target:
        reason = f"Daily profit target reached (${profit_target:,.2f})"
        set_agent_halt(agent_name, stopped=True, reason=reason)
        bus.publish("risk_stop_triggered", {"agent": agent_name, "reason": reason, "limit_type": "profit"}, agent="risk")
        return False, reason

    loss_limit = abs(float(agent_ctrl.get("daily_loss_limit", 0.0) or 0.0))
    if loss_limit > 0 and pnl <= -loss_limit:
        reason = f"Daily loss limit reached (${loss_limit:,.2f})"
        set_agent_halt(agent_name, stopped=True, reason=reason)
        bus.publish("risk_stop_triggered", {"agent": agent_name, "reason": reason, "limit_type": "loss"}, agent="risk")
        return False, reason

    return True, ""


def check_post_trade_thresholds(agent_name: str) -> None:
    # Reuse pre-check logic with zero notional to trigger pnl threshold halts.
    can_agent_trade(agent_name, order_notional=0.0)
