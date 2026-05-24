"""Scenario persistence and management."""

import json
import uuid
from datetime import datetime
from pathlib import Path

from config import SCENARIOS_DIR
from models.schemas import KPIResponse, ScenarioCreate, ScenarioResponse
from services.analytics import compute_kpis
from services.optimization import compare_scenario_kpis
from services.spatial import apply_scenario_overrides, load_all_geojson


def _scenario_path(scenario_id: str) -> Path:
    return SCENARIOS_DIR / f"{scenario_id}.json"


def list_scenarios() -> list[ScenarioResponse]:
    scenarios = []
    for path in sorted(SCENARIOS_DIR.glob("*.json")):
        with open(path) as f:
            data = json.load(f)
        scenarios.append(ScenarioResponse(**data))
    return scenarios


def get_scenario(scenario_id: str) -> ScenarioResponse | None:
    path = _scenario_path(scenario_id)
    if not path.exists():
        return None
    with open(path) as f:
        data = json.load(f)
    return ScenarioResponse(**data)


def save_scenario(payload: ScenarioCreate, scenario_id: str | None = None) -> ScenarioResponse:
    base = load_all_geojson()
    scenario_data = {
        "zones": payload.zones or base["zones"],
        "shelters": payload.shelters or base["shelters"],
        "road_closures": payload.road_closures,
    }
    merged = apply_scenario_overrides(base, scenario_data)
    kpis = compute_kpis(merged)

    sid = scenario_id or f"scenario-{uuid.uuid4().hex[:8]}"
    now = datetime.utcnow().isoformat()

    scenario = {
        "id": sid,
        "name": payload.name,
        "description": payload.description,
        "is_baseline": False,
        "data": merged,
        "kpis": kpis.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    with open(_scenario_path(sid), "w") as f:
        json.dump(scenario, f, indent=2, default=str)

    return ScenarioResponse(**scenario)


def update_scenario_data(scenario_id: str, data: dict) -> ScenarioResponse | None:
    existing = get_scenario(scenario_id)
    if not existing:
        return None

    base = load_all_geojson()
    merged = apply_scenario_overrides(base, data)
    kpis = compute_kpis(merged)

    scenario = {
        "id": scenario_id,
        "name": existing.name,
        "description": existing.description,
        "is_baseline": existing.is_baseline,
        "data": merged,
        "kpis": kpis.model_dump(),
        "created_at": existing.created_at.isoformat() if existing.created_at else None,
        "updated_at": datetime.utcnow().isoformat(),
    }

    with open(_scenario_path(scenario_id), "w") as f:
        json.dump(scenario, f, indent=2, default=str)

    return ScenarioResponse(**scenario)


def compare_scenarios(baseline_id: str, proposed_id: str) -> dict | None:
    baseline = get_scenario(baseline_id)
    proposed = get_scenario(proposed_id)
    if not baseline or not proposed:
        return None

    return {
        "baseline": baseline,
        "proposed": proposed,
        "kpi_diff": compare_scenario_kpis(baseline.kpis, proposed.kpis),
    }


def export_scenario_geojson(scenario_id: str) -> dict | None:
    scenario = get_scenario(scenario_id)
    if not scenario:
        return None
    return {
        "zones": scenario.data.get("zones"),
        "shelters": scenario.data.get("shelters"),
        "facilities": scenario.data.get("facilities"),
        "hazards": scenario.data.get("hazards"),
        "roads": scenario.data.get("roads"),
    }
