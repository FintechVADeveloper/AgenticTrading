"""Analytics and optimization API."""

from fastapi import APIRouter, Query

from models.schemas import OptimizationRequest, OptimizationResponse
from services.optimization import suggest_shelter_locations
from services.scenario import get_scenario
from services.spatial import load_all_geojson

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _get_data(scenario_id: str | None = None) -> dict:
    if scenario_id:
        scenario = get_scenario(scenario_id)
        if scenario:
            return scenario.data
    return load_all_geojson()


@router.post("/optimize-shelters", response_model=OptimizationResponse)
def optimize_shelters(
    payload: OptimizationRequest,
    scenario_id: str | None = Query(None),
):
    data = _get_data(scenario_id)
    result = suggest_shelter_locations(
        data.get("zones", {}),
        data.get("shelters", {}),
        data.get("hazards", {}),
        num_suggestions=payload.num_suggestions,
        max_travel_minutes=payload.max_travel_minutes,
    )
    return OptimizationResponse(**result)
