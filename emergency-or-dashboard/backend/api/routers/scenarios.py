"""Scenario management API."""

from fastapi import APIRouter, HTTPException

from models.schemas import ScenarioCompareResponse, ScenarioCreate, ScenarioResponse
from services.scenario import (
    compare_scenarios,
    export_scenario_geojson,
    get_scenario,
    list_scenarios,
    save_scenario,
    update_scenario_data,
)

router = APIRouter(prefix="/api/scenarios", tags=["scenarios"])


@router.get("", response_model=list[ScenarioResponse])
def list_all():
    return list_scenarios()


@router.get("/{scenario_id}", response_model=ScenarioResponse)
def get_one(scenario_id: str):
    scenario = get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(404, "Scenario not found")
    return scenario


@router.post("", response_model=ScenarioResponse)
def create(payload: ScenarioCreate):
    return save_scenario(payload)


@router.put("/{scenario_id}", response_model=ScenarioResponse)
def update(scenario_id: str, data: dict):
    scenario = update_scenario_data(scenario_id, data)
    if not scenario:
        raise HTTPException(404, "Scenario not found")
    return scenario


@router.get("/{baseline_id}/compare/{proposed_id}")
def compare(baseline_id: str, proposed_id: str):
    result = compare_scenarios(baseline_id, proposed_id)
    if not result:
        raise HTTPException(404, "One or both scenarios not found")
    return result


@router.get("/{scenario_id}/export")
def export_geojson(scenario_id: str):
    result = export_scenario_geojson(scenario_id)
    if not result:
        raise HTTPException(404, "Scenario not found")
    return result
