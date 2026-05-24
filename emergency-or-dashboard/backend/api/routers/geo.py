"""GeoREST API — serve map layers and spatial data."""

from fastapi import APIRouter, HTTPException, Query

from services.analytics import compute_kpis, hazard_heatmap_points, hazard_trends, shelter_capacity_chart
from services.routing import compute_isochrone_circles, shelter_reach_analysis
from services.spatial import load_all_geojson
from services.scenario import get_scenario

router = APIRouter(prefix="/api/geo", tags=["geo"])


def _get_data(scenario_id: str | None = None) -> dict:
    if scenario_id:
        scenario = get_scenario(scenario_id)
        if scenario:
            return scenario.data
    return load_all_geojson()


@router.get("/layers")
def get_all_layers(scenario_id: str | None = Query(None)):
    data = _get_data(scenario_id)
    return {
        "zones": data.get("zones"),
        "shelters": data.get("shelters"),
        "facilities": data.get("facilities"),
        "hazards": data.get("hazards"),
        "roads": data.get("roads"),
    }


@router.get("/layers/{layer}")
def get_layer(layer: str, scenario_id: str | None = Query(None)):
    data = _get_data(scenario_id)
    mapping = {
        "zones": "zones",
        "shelters": "shelters",
        "facilities": "facilities",
        "hazards": "hazards",
        "roads": "roads",
    }
    if layer not in mapping:
        raise HTTPException(404, f"Unknown layer: {layer}")
    return data.get(mapping[layer])


@router.get("/kpis")
def get_kpis(scenario_id: str | None = Query(None)):
    data = _get_data(scenario_id)
    return compute_kpis(data)


@router.get("/heatmap")
def get_heatmap(
    hazard_type: str | None = Query(None),
    year: int | None = Query(None),
    scenario_id: str | None = Query(None),
):
    data = _get_data(scenario_id)
    points = hazard_heatmap_points(data.get("hazards", {}), hazard_type, year)
    return {"points": points, "count": len(points)}


@router.get("/hazard-trends")
def get_hazard_trends(scenario_id: str | None = Query(None)):
    data = _get_data(scenario_id)
    return hazard_trends(data.get("hazards", {}))


@router.get("/shelter-capacity")
def get_shelter_capacity(scenario_id: str | None = Query(None)):
    data = _get_data(scenario_id)
    return shelter_capacity_chart(data.get("shelters", {}))


@router.get("/isochrones/{shelter_id}")
async def get_isochrones(shelter_id: str, scenario_id: str | None = Query(None)):
    data = _get_data(scenario_id)
    shelters = data.get("shelters", {}).get("features", [])
    shelter = next((f for f in shelters if f["properties"]["id"] == shelter_id), None)
    if not shelter:
        raise HTTPException(404, "Shelter not found")

    lng, lat = shelter["geometry"]["coordinates"]
    circles = compute_isochrone_circles(lng, lat, [5, 10, 15, 20])
    return {"type": "FeatureCollection", "features": circles}


@router.get("/coverage")
async def get_coverage(
    max_minutes: float = Query(15.0),
    scenario_id: str | None = Query(None),
):
    data = _get_data(scenario_id)
    result = await shelter_reach_analysis(
        data.get("shelters", {}),
        data.get("zones", {}),
        max_minutes,
    )
    return result
