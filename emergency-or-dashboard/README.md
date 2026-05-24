# Emergency OR Dashboard

Interactive web-based tool for emergency managers to support decisions related to **evacuation zones** and **asset management**. Built in the spirit of [interactive-or.net](https://interactive-or.net/) tools like ResponsePro — combining map visualization, what-if scenario editing, and analytics-driven decision support.

## Features

### Manager Dashboard (`/`)
- **Interactive map** with evacuation zones, shelters, facilities, hazard events, and road network
- **Hazard heatmap** with type filtering (hurricane, flood, wildfire)
- **KPI panel** — population at risk, shelter utilization, coverage metrics
- **Zone editing** — draw/modify evacuation zone polygons on the map
- **Scenario management** — save, load, compare, and export scenarios as GeoJSON
- **Coverage analysis** — identify zones outside 15-minute shelter reach
- **Shelter optimization** — greedy heuristic suggests new shelter locations
- **Asset inventory** — CRUD for supplies, vehicles, and equipment
- **Planning assistant** — text and voice chat with tool-calling over scenario data

### Resident Portal (`/resident`)
- Address-based evacuation zone lookup
- Nearest shelter with distance and capacity
- Read-only, mobile-friendly interface

## Architecture

```
emergency-or-dashboard/
├── backend/           # FastAPI + GeoPandas + Shapely
│   ├── api/           # REST + WebSocket endpoints
│   ├── services/      # Spatial, routing, analytics, optimization, agent
│   ├── models/        # SQLAlchemy + Pydantic schemas
│   ├── data/          # Sample GeoJSON datasets (pilot region)
│   └── scenarios/     # Saved scenario JSON files
├── frontend/          # React + TypeScript + MapLibre GL
│   └── src/
│       ├── components/map/
│       ├── components/scenario/
│       ├── components/kpi/
│       ├── components/agent/
│       └── pages/
├── docker-compose.yml # PostGIS (optional)
├── start.sh           # Production: build + serve
└── dev.sh             # Development: hot reload
```

## Quick Start

### Development (recommended)

```bash
cd emergency-or-dashboard
chmod +x dev.sh start.sh
./dev.sh
```

- Manager dashboard: http://localhost:5173
- API docs: http://localhost:8000/docs

### Production

```bash
./start.sh
```

Serves built frontend + API on http://localhost:8000

### With PostGIS (optional)

```bash
docker compose up -d db
export DATABASE_URL=postgresql+asyncpg://emergency:emergency@localhost:5432/emergency_db
export DATABASE_URL_SYNC=postgresql://emergency:emergency@localhost:5432/emergency_db
cd backend && python scripts/ingest_data.py
```

## Sample Data

Pilot region: South Florida sample area with:
- 3 evacuation zones (mandatory + advisory)
- 4 shelters with capacity/occupancy
- 4 facilities (EOC, fire station, hospital, depot)
- 8 historical hazard events
- Road network + 8 tracked assets

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/geo/layers` | All map layers |
| `GET /api/geo/kpis` | System KPIs |
| `GET /api/geo/heatmap` | Hazard heatmap points |
| `GET /api/geo/coverage` | Shelter reach analysis |
| `GET/POST /api/scenarios` | Scenario CRUD |
| `GET/POST/PUT/DELETE /api/assets` | Asset inventory |
| `POST /api/analytics/optimize-shelters` | Shelter placement suggestions |
| `POST /api/public/lookup` | Resident address lookup |
| `POST /api/agent/chat` | Planning assistant |
| `WS /ws` | Real-time KPI updates |

## Conversational Assistant

Try these queries in the chat panel:
- "Which shelters are over 80% capacity?"
- "Show mandatory evacuation zones"
- "List deployed assets"
- "Give me a system overview"

Voice input uses the Web Speech API; responses can be read aloud via browser TTS.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | (optional) | PostGIS async connection |
| `USE_OSRM` | `false` | Enable OSRM routing |
| `OSRM_URL` | `http://localhost:5000` | OSRM server URL |
| `ANTHROPIC_API_KEY` | (optional) | LLM-enhanced chat |

## Expansion Path

1. **Real data integration** — replace sample GeoJSON with team datasets
2. **OSRM routing** — preprocessed OSM graph for accurate isochrones
3. **PostGIS persistence** — spatial queries at scale
4. **Multi-hazard models** — parameterized zone logic per disaster type
5. **Alert subscriptions** — resident notification system
