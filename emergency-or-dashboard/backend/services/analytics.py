"""Analytics and KPI computation."""

from datetime import datetime

from models.schemas import KPIResponse
from services.spatial import features_to_gdf, load_all_geojson


def compute_kpis(data: dict | None = None) -> KPIResponse:
    """Compute system KPIs from scenario data."""
    if data is None:
        data = load_all_geojson()

    zones_gdf = features_to_gdf(data.get("zones", {}))
    shelters_gdf = features_to_gdf(data.get("shelters", {}))
    hazards = data.get("hazards", {}).get("features", [])
    assets = data.get("assets", [])
    facilities = data.get("facilities", {}).get("features", [])

    zone_count = len(zones_gdf)
    mandatory = len(zones_gdf[zones_gdf["level"] == "mandatory"]) if not zones_gdf.empty and "level" in zones_gdf.columns else 0
    advisory = len(zones_gdf[zones_gdf["level"] == "advisory"]) if not zones_gdf.empty and "level" in zones_gdf.columns else 0

    total_pop = int(zones_gdf["population"].sum()) if not zones_gdf.empty and "population" in zones_gdf.columns else 0
    mandatory_pop = (
        int(zones_gdf[zones_gdf["level"] == "mandatory"]["population"].sum())
        if not zones_gdf.empty and "level" in zones_gdf.columns
        else 0
    )

    total_cap = int(shelters_gdf["capacity"].sum()) if not shelters_gdf.empty and "capacity" in shelters_gdf.columns else 0
    total_occ = int(shelters_gdf["occupancy"].sum()) if not shelters_gdf.empty and "occupancy" in shelters_gdf.columns else 0
    util_pct = round((total_occ / total_cap * 100) if total_cap else 0, 1)

    return KPIResponse(
        zone_count=zone_count,
        mandatory_zones=mandatory,
        advisory_zones=advisory,
        total_population_at_risk=total_pop,
        mandatory_population=mandatory_pop,
        total_shelter_capacity=total_cap,
        total_shelter_occupancy=total_occ,
        shelter_utilization_pct=util_pct,
        shelter_count=len(shelters_gdf),
        facility_count=len(facilities),
        asset_count=len(assets),
        hazard_event_count=len(hazards),
    )


def hazard_heatmap_points(hazards_geojson: dict, hazard_type: str | None = None, year: int | None = None) -> list[dict]:
    """Return weighted points for heatmap visualization."""
    features = hazards_geojson.get("features", [])
    points = []
    for f in features:
        props = f.get("properties", {})
        if hazard_type and props.get("type") != hazard_type:
            continue
        ts = props.get("timestamp", "")
        if year and ts and not str(ts).startswith(str(year)):
            continue
        coords = f["geometry"]["coordinates"]
        points.append({
            "lng": coords[0],
            "lat": coords[1],
            "weight": props.get("severity", 1),
            "type": props.get("type"),
            "timestamp": ts,
        })
    return points


def hazard_trends(hazards_geojson: dict) -> dict:
    """Aggregate hazard events by type and year."""
    features = hazards_geojson.get("features", [])
    by_type: dict[str, int] = {}
    by_year: dict[str, int] = {}
    by_month: dict[str, int] = {}

    for f in features:
        props = f.get("properties", {})
        htype = props.get("type", "unknown")
        by_type[htype] = by_type.get(htype, 0) + 1

        ts = props.get("timestamp", "")
        if ts:
            try:
                dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
                yr = str(dt.year)
                mo = f"{dt.year}-{dt.month:02d}"
                by_year[yr] = by_year.get(yr, 0) + 1
                by_month[mo] = by_month.get(mo, 0) + 1
            except ValueError:
                pass

    return {"by_type": by_type, "by_year": by_year, "by_month": by_month}


def shelter_capacity_chart(shelters_geojson: dict) -> list[dict]:
    """Return capacity vs occupancy per shelter for charts."""
    gdf = features_to_gdf(shelters_geojson)
    chart = []
    for _, row in gdf.iterrows():
        chart.append({
            "id": row.get("id", ""),
            "name": row.get("name", ""),
            "capacity": int(row.get("capacity", 0)),
            "occupancy": int(row.get("occupancy", 0)),
            "utilization_pct": round(
                (int(row.get("occupancy", 0)) / int(row.get("capacity", 1))) * 100, 1
            ),
        })
    return chart
