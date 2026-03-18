"""FastAPI application — REST API + WebSocket for the trading dashboard."""

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

# Ensure project root is on PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

import utils.event_bus as bus
from api.routers import account, trades, agents, learning
from utils.logger import get_logger

logger = get_logger("api")

# ── App setup ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("API server starting")
    yield
    logger.info("API server shutting down")


app = FastAPI(
    title="AgenticTrading Dashboard API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────────────────────

app.include_router(account.router)
app.include_router(trades.router)
app.include_router(agents.router)
app.include_router(learning.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ── WebSocket ──────────────────────────────────────────────────────────────────

class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)
        logger.info("WS client connected (%d total)", len(self.active))

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)
        logger.info("WS client disconnected (%d remaining)", len(self.active))

    async def broadcast(self, data: str):
        dead = []
        for ws in self.active:
            try:
                await ws.send_text(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    q = bus.subscribe()
    try:
        # Forward event bus events to this client
        while True:
            # Poll the queue in a non-blocking way inside the async loop
            try:
                event = q.get_nowait()
                await ws.send_text(json.dumps(event, default=str))
            except Exception:
                pass

            # Also handle any messages from the client (ping/pong keepalive)
            await asyncio.sleep(0.1)
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(q)
        manager.disconnect(ws)


# ── Periodic state pusher ──────────────────────────────────────────────────────

@app.on_event("startup")
async def start_state_pusher():
    """Push a full state snapshot to all WS clients every 10 seconds."""
    asyncio.create_task(_state_pusher())


async def _state_pusher():
    from utils.state_manager import get_daily_state, get_today_trades
    from market.broker import Broker
    from market.data_provider import get_market_conditions

    _broker = Broker()
    while True:
        await asyncio.sleep(10)
        try:
            snapshot = {
                "type": "state_snapshot",
                "agent": "system",
                "timestamp": __import__("datetime").datetime.now().isoformat(),
                "data": {
                    "account": _broker.get_account(),
                    "positions": _broker.get_positions(),
                    "daily_state": get_daily_state(),
                    "trade_count": len(get_today_trades()),
                },
            }
            if manager.active:
                await manager.broadcast(json.dumps(snapshot, default=str))
        except Exception as exc:
            logger.debug("State pusher error: %s", exc)


# ── Static files (React build) ─────────────────────────────────────────────────

_static = Path(__file__).parent.parent / "dashboard" / "dist"
if _static.exists():
    app.mount("/", StaticFiles(directory=str(_static), html=True), name="static")
