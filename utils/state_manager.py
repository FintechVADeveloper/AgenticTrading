"""Shared state manager — persists intraday state as JSON files."""

import copy
import json
import threading
from datetime import date, datetime
from pathlib import Path
from typing import Any

from config import TRADES_DIR, LEARNING_DIR
from utils.logger import get_logger

logger = get_logger("state_manager")
_lock = threading.Lock()


def _today() -> str:
    return date.today().isoformat()


def _trades_file() -> Path:
    return TRADES_DIR / f"trades_{_today()}.json"


def _learning_file() -> Path:
    return LEARNING_DIR / "learning_state.json"


def _daily_state_file() -> Path:
    return TRADES_DIR / f"daily_state_{_today()}.json"


# ── Trade log ──────────────────────────────────────────────────────────────────

def log_trade(trade: dict) -> None:
    """Append a trade record to today's trade log."""
    trade["timestamp"] = datetime.now().isoformat()
    with _lock:
        path = _trades_file()
        records = _load_json(path, default=[])
        records.append(trade)
        _save_json(path, records)
    logger.debug("Trade logged: %s", trade)


def get_today_trades() -> list[dict]:
    return _load_json(_trades_file(), default=[])


# ── Daily state (positions, P&L, trade counts) ────────────────────────────────

def get_daily_state() -> dict:
    default = {
        "date": _today(),
        "trade_count": 0,
        "open_positions": {},   # symbol -> {qty, avg_price, strategy}
        "realized_pnl": 0.0,
        "daily_realized_pnl": 0.0,
        "daily_unrealized_pnl": 0.0,
        "agent_signals": {},    # agent_name -> list of signals
        "agent_allocations": {},  # agent_name -> allocated_capital
        "agent_notional": {},   # agent_name -> total traded notional today
        "agent_pnl": {},        # agent_name -> realized pnl today
        "agent_runtime": {},    # agent_name -> {stopped: bool, reason: str}
        "position_cost_basis": {},  # symbol -> {"qty": float, "avg_price": float}
    }
    loaded = _load_json(_daily_state_file(), default=default)
    return _deep_update(default, loaded)


def update_daily_state(updates: dict) -> dict:
    with _lock:
        state = get_daily_state()
        _deep_update(state, updates)
        _save_json(_daily_state_file(), state)
    return state


def record_signal(agent_name: str, signal: dict) -> None:
    with _lock:
        state = get_daily_state()
        signals = state.setdefault("agent_signals", {})
        agent_signals = signals.setdefault(agent_name, [])
        signal["timestamp"] = datetime.now().isoformat()
        agent_signals.append(signal)
        _save_json(_daily_state_file(), state)


# ── Learning state (persists across days) ─────────────────────────────────────

def get_learning_state() -> dict:
    default = {
        "strategy_performance": {},   # strategy -> {wins, losses, pnl, accuracy}
        "best_setups": [],            # top performing patterns
        "market_regimes": [],         # recent market conditions
        "parameter_adjustments": {},  # strategy -> parameter overrides
        "cumulative_realized_pnl": 0.0,
        "last_updated": None,
        "daily_reports": [],          # list of daily summary dicts
    }
    loaded = _load_json(_learning_file(), default=default)
    return _deep_update(default, loaded)


def update_learning_state(updates: dict) -> dict:
    with _lock:
        state = get_learning_state()
        _deep_update(state, updates)
        state["last_updated"] = datetime.now().isoformat()
        _save_json(_learning_file(), state)
    return state


def append_daily_report(report: dict) -> None:
    with _lock:
        state = get_learning_state()
        reports = state.setdefault("daily_reports", [])
        report["date"] = _today()
        reports.append(report)
        # Keep last 90 days
        state["daily_reports"] = reports[-90:]
        state["last_updated"] = datetime.now().isoformat()
        _save_json(_learning_file(), state)


# ── Runtime risk & PnL helpers ────────────────────────────────────────────────

def increment_daily_metrics(agent_name: str, *, notional_delta: float = 0.0, pnl_delta: float = 0.0) -> dict:
    with _lock:
        state = get_daily_state()
        state.setdefault("agent_notional", {})
        state.setdefault("agent_pnl", {})
        state["agent_notional"][agent_name] = float(state["agent_notional"].get(agent_name, 0.0)) + float(notional_delta)
        state["agent_pnl"][agent_name] = float(state["agent_pnl"].get(agent_name, 0.0)) + float(pnl_delta)
        state["daily_realized_pnl"] = float(state.get("daily_realized_pnl", 0.0)) + float(pnl_delta)
        state["realized_pnl"] = float(state.get("daily_realized_pnl", 0.0))
        _save_json(_daily_state_file(), state)
        return copy.deepcopy(state)


def set_agent_halt(agent_name: str, *, stopped: bool, reason: str = "") -> dict:
    with _lock:
        state = get_daily_state()
        runtime = state.setdefault("agent_runtime", {})
        runtime[agent_name] = {
            "stopped": bool(stopped),
            "reason": reason,
            "updated_at": datetime.now().isoformat(),
        }
        _save_json(_daily_state_file(), state)
        return copy.deepcopy(state)


def increment_cumulative_pnl(delta: float) -> dict:
    with _lock:
        learning = get_learning_state()
        learning["cumulative_realized_pnl"] = float(learning.get("cumulative_realized_pnl", 0.0)) + float(delta)
        learning["last_updated"] = datetime.now().isoformat()
        _save_json(_learning_file(), learning)
        return copy.deepcopy(learning)


def get_cumulative_pnl() -> float:
    state = get_learning_state()
    return float(state.get("cumulative_realized_pnl", 0.0))


# ── Helpers ────────────────────────────────────────────────────────────────────

def _load_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text())
    except Exception as exc:
        logger.warning("Failed to load %s: %s", path, exc)
    return default


def _save_json(path: Path, data: Any) -> None:
    try:
        path.write_text(json.dumps(data, indent=2, default=str))
    except Exception as exc:
        logger.error("Failed to save %s: %s", path, exc)


def _deep_update(base: dict, updates: dict) -> dict:
    for k, v in updates.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v
    return base
