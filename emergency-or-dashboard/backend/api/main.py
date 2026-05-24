"""FastAPI application entry point."""

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

sys.path.insert(0, str(Path(__file__).parent.parent))

from api.routers import agent, analytics, assets, geo, public, scenarios
from config import MAP_CENTER, MAP_ZOOM, SCENARIOS_DIR
from services.analytics import compute_kpis
from services.scenario import get_scenario, list_scenarios
from services.spatial import load_all_geojson

# Ensure scenarios dir exists and baseline is created
SCENARIOS_DIR.mkdir(exist_ok=True)
if not (SCENARIOS_DIR / "baseline.json").exists():
    from services.scenario import save_scenario
    from models.schemas import ScenarioCreate

    base = load_all_geojson()
    save_scenario(ScenarioCreate(name="Baseline", description="Default configuration"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Emergency OR Dashboard API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(geo.router)
app.include_router(scenarios.router)
app.include_router(assets.router)
app.include_router(analytics.router)
app.include_router(public.router)
app.include_router(agent.router)


@app.get("/api/health")
def health():
    return {"status": "ok", "map_center": MAP_CENTER, "map_zoom": MAP_ZOOM}


@app.get("/api/config")
def config():
    return {"map_center": MAP_CENTER, "map_zoom": MAP_ZOOM}


class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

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
    try:
        # Send initial KPI snapshot
        kpis = compute_kpis()
        await ws.send_text(json.dumps({"type": "kpi_snapshot", "data": kpis.model_dump()}))

        while True:
            try:
                msg = await asyncio.wait_for(ws.receive_text(), timeout=30.0)
                data = json.loads(msg)
                if data.get("type") == "refresh_kpis":
                    scenario_id = data.get("scenario_id")
                    if scenario_id:
                        scenario = get_scenario(scenario_id)
                        kpis_data = scenario.kpis if scenario else compute_kpis().model_dump()
                    else:
                        kpis_data = compute_kpis().model_dump()
                    await ws.send_text(json.dumps({"type": "kpi_snapshot", "data": kpis_data}))
            except asyncio.TimeoutError:
                # Periodic heartbeat with KPI update
                kpis = compute_kpis()
                await ws.send_text(json.dumps({"type": "heartbeat", "data": kpis.model_dump()}))
    except WebSocketDisconnect:
        manager.disconnect(ws)


# Serve frontend static files in production
frontend_dist = Path(__file__).parent.parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="static")
