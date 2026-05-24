"""Data ingestion pipeline — load GeoJSON/CSV into PostGIS or file-backed store."""

import json
import uuid
from datetime import datetime
from pathlib import Path

import geopandas as gpd
from geoalchemy2.shape import from_shape
from sqlalchemy import text

from config import DATA_DIR, SCENARIOS_DIR
from models.database import (
    Asset,
    EvacuationZone,
    Facility,
    HazardEvent,
    RoadSegment,
    Scenario,
    Shelter,
    SyncSession,
    init_db_sync,
)


def _load_geojson(filename: str) -> gpd.GeoDataFrame:
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing data file: {path}")
    return gpd.read_file(path)


def ingest_all(clear: bool = True) -> dict:
    """Ingest all sample datasets into PostGIS."""
    init_db_sync()

    with SyncSession() as session:
        if clear:
            for table in [
                "evacuation_zones",
                "shelters",
                "facilities",
                "hazard_events",
                "road_segments",
                "assets",
                "scenarios",
            ]:
                session.execute(text(f"TRUNCATE TABLE {table} CASCADE"))
            session.commit()

        # Evacuation zones
        zones_gdf = _load_geojson("evacuation_zones.geojson")
        for _, row in zones_gdf.iterrows():
            props = row.drop("geometry").to_dict()
            session.add(
                EvacuationZone(
                    id=props["id"],
                    name=props["name"],
                    level=props.get("level", "advisory"),
                    population=int(props.get("population", 0)),
                    status=props.get("status", "active"),
                    geom=from_shape(row.geometry, srid=4326),
                )
            )

        # Shelters
        shelters_gdf = _load_geojson("shelters.geojson")
        for _, row in shelters_gdf.iterrows():
            props = row.drop("geometry").to_dict()
            session.add(
                Shelter(
                    id=props["id"],
                    name=props["name"],
                    capacity=int(props.get("capacity", 0)),
                    occupancy=int(props.get("occupancy", 0)),
                    accessibility=bool(props.get("accessibility", True)),
                    status=props.get("status", "available"),
                    geom=from_shape(row.geometry, srid=4326),
                )
            )

        # Facilities
        facilities_gdf = _load_geojson("facilities.geojson")
        for _, row in facilities_gdf.iterrows():
            props = row.drop("geometry").to_dict()
            session.add(
                Facility(
                    id=props["id"],
                    name=props["name"],
                    type=props.get("type", "other"),
                    status=props.get("status", "operational"),
                    geom=from_shape(row.geometry, srid=4326),
                )
            )

        # Hazard events
        hazards_gdf = _load_geojson("hazard_events.geojson")
        for _, row in hazards_gdf.iterrows():
            props = row.drop("geometry").to_dict()
            ts = props.get("timestamp")
            if isinstance(ts, str):
                ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            session.add(
                HazardEvent(
                    id=props["id"],
                    type=props["type"],
                    severity=int(props.get("severity", 1)),
                    timestamp=ts,
                    description=props.get("description", ""),
                    geom=from_shape(row.geometry, srid=4326),
                )
            )

        # Road network
        roads_gdf = _load_geojson("road_network.geojson")
        for _, row in roads_gdf.iterrows():
            props = row.drop("geometry").to_dict()
            session.add(
                RoadSegment(
                    id=props["id"],
                    name=props.get("name", ""),
                    closed=bool(props.get("closed", False)),
                    geom=from_shape(row.geometry, srid=4326),
                )
            )

        # Assets from JSON
        assets_path = DATA_DIR / "assets.json"
        with open(assets_path) as f:
            assets = json.load(f)
        for a in assets:
            session.add(Asset(**a))

        session.commit()

    # Create baseline scenario from ingested data
    baseline = _build_baseline_scenario()
    return {"status": "ok", "counts": _count_records(), "baseline_scenario": baseline}


def _count_records() -> dict:
    with SyncSession() as session:
        return {
            "zones": session.query(EvacuationZone).count(),
            "shelters": session.query(Shelter).count(),
            "facilities": session.query(Facility).count(),
            "hazards": session.query(HazardEvent).count(),
            "roads": session.query(RoadSegment).count(),
            "assets": session.query(Asset).count(),
        }


def _build_baseline_scenario() -> str:
    """Create baseline scenario JSON from DB state."""
    from services.analytics import compute_kpis
    from services.spatial import load_all_geojson

    data = load_all_geojson()
    kpis = compute_kpis(data)

    scenario_id = "baseline"
    scenario = {
        "id": scenario_id,
        "name": "Baseline",
        "description": "Default evacuation configuration from ingested data",
        "is_baseline": True,
        "data": data,
        "kpis": kpis.model_dump(),
    }

    with SyncSession() as session:
        existing = session.get(Scenario, scenario_id)
        if existing:
            existing.data = scenario["data"]
            existing.kpis = scenario["kpis"]
        else:
            session.add(
                Scenario(
                    id=scenario_id,
                    name=scenario["name"],
                    description=scenario["description"],
                    is_baseline=True,
                    data=scenario["data"],
                    kpis=scenario["kpis"],
                )
            )
        session.commit()

    # Also save to file for file-only mode
    out = SCENARIOS_DIR / f"{scenario_id}.json"
    with open(out, "w") as f:
        json.dump(scenario, f, indent=2, default=str)

    return scenario_id


def export_geojson(layer: str) -> dict:
    """Export a layer as GeoJSON FeatureCollection."""
    mapping = {
        "zones": ("evacuation_zones.geojson", EvacuationZone),
        "shelters": ("shelters.geojson", Shelter),
        "facilities": ("facilities.geojson", Facility),
        "hazards": ("hazard_events.geojson", HazardEvent),
        "roads": ("road_network.geojson", RoadSegment),
    }
    if layer not in mapping:
        raise ValueError(f"Unknown layer: {layer}")

    filename, _model = mapping[layer]
    gdf = _load_geojson(filename)
    return json.loads(gdf.to_json())


if __name__ == "__main__":
    result = ingest_all()
    print(json.dumps(result, indent=2))
