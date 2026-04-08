"""PnL summary endpoints for dashboard."""

from __future__ import annotations

from fastapi import APIRouter

import config
from utils.state_manager import get_cumulative_pnl, get_daily_state

router = APIRouter(prefix="/api/pnl", tags=["pnl"])


@router.get("/summary")
def pnl_summary():
    daily = get_daily_state()
    return {
        "daily_realized_pnl": float(daily.get("daily_realized_pnl", 0.0)),
        "daily_unrealized_pnl": float(daily.get("daily_unrealized_pnl", 0.0)),
        "daily_total_pnl": float(daily.get("daily_realized_pnl", 0.0)) + float(daily.get("daily_unrealized_pnl", 0.0)),
        "cumulative_realized_pnl": float(get_cumulative_pnl()),
        "by_agent": {
            name: {
                "pnl": float(daily.get("agent_pnl", {}).get(name, 0.0)),
                "notional": float(daily.get("agent_notional", {}).get(name, 0.0)),
                "runtime": daily.get("agent_runtime", {}).get(name, {"stopped": False, "reason": ""}),
            }
            for name in config.STRATEGY_AGENTS
        },
    }
