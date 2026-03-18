"""Event bus — decoupled pub/sub between the trading system and the API layer.

The trading agents push events here; the FastAPI WebSocket layer subscribes
to broadcast them to connected browser clients.  Uses a thread-safe queue so
the synchronous agent loop and the async FastAPI server can coexist.
"""

import queue
import threading
from datetime import datetime
from typing import Any

_bus_lock = threading.Lock()
_subscribers: list[queue.Queue] = []


# ── Publishing (called by trading agents) ──────────────────────────────────────

def publish(event_type: str, data: Any, agent: str = "system") -> None:
    """Publish an event to all subscribers."""
    event = {
        "type": event_type,
        "agent": agent,
        "data": data,
        "timestamp": datetime.now().isoformat(),
    }
    with _bus_lock:
        dead = []
        for q in _subscribers:
            try:
                q.put_nowait(event)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _subscribers.remove(q)


# ── Subscription (called by FastAPI WebSocket handler) ────────────────────────

def subscribe(maxsize: int = 500) -> queue.Queue:
    """Create and register a new subscriber queue. Returns the queue."""
    q: queue.Queue = queue.Queue(maxsize=maxsize)
    with _bus_lock:
        _subscribers.append(q)
    return q


def unsubscribe(q: queue.Queue) -> None:
    """Remove a subscriber queue (called when WebSocket disconnects)."""
    with _bus_lock:
        if q in _subscribers:
            _subscribers.remove(q)


# ── Convenience helpers ────────────────────────────────────────────────────────

def agent_thinking(agent: str, text: str) -> None:
    publish("agent_thinking", {"text": text}, agent=agent)


def agent_tool_call(agent: str, tool: str, input_data: dict, result: Any) -> None:
    publish("tool_call", {"tool": tool, "input": input_data, "result": result}, agent=agent)


def agent_decision(agent: str, decision: dict) -> None:
    publish("agent_decision", decision, agent=agent)


def trade_executed(agent: str, trade: dict) -> None:
    publish("trade_executed", trade, agent=agent)


def agent_started(agent: str) -> None:
    publish("agent_started", {"agent": agent}, agent=agent)


def agent_finished(agent: str, summary: str) -> None:
    publish("agent_finished", {"agent": agent, "summary": summary}, agent=agent)


def market_update(data: dict) -> None:
    publish("market_update", data, agent="system")
