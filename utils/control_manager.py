"""Control settings manager for per-agent runtime limits."""

from __future__ import annotations

import copy
import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

import config
from utils.logger import get_logger

logger = get_logger("control_manager")
_lock = threading.Lock()
_CONTROL_FILE = Path(config.DATA_DIR) / "control_state.json"


def _default_state() -> dict:
    return copy.deepcopy(config.AGENT_CONTROL_DEFAULTS)


def get_control_state() -> dict:
    state = _default_state()
    if _CONTROL_FILE.exists():
        try:
            loaded = json.loads(_CONTROL_FILE.read_text())
            _deep_update(state, loaded)
        except Exception as exc:
            logger.warning("Failed to load control state: %s", exc)
    state["updated_at"] = state.get("updated_at")
    return state


def update_control_state(updates: dict[str, Any]) -> dict:
    with _lock:
        state = get_control_state()
        _deep_update(state, updates)
        state["updated_at"] = datetime.now().isoformat()
        try:
            _CONTROL_FILE.write_text(json.dumps(state, indent=2, default=str))
        except Exception as exc:
            logger.error("Failed to save control state: %s", exc)
    return state


def set_agent_enabled(agent_name: str, enabled: bool) -> dict:
    return update_control_state({"agents": {agent_name: {"enabled": enabled}}})


def get_agent_controls(agent_name: str) -> dict:
    state = get_control_state()
    defaults = _default_state().get("agents", {}).get(agent_name, {})
    merged = copy.deepcopy(defaults)
    _deep_update(merged, state.get("agents", {}).get(agent_name, {}))
    return merged


def _deep_update(base: dict, updates: dict) -> dict:
    for k, v in updates.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v
    return base
