"""Spatial data loading and GeoJSON utilities."""

import json
from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point, mapping, shape
from shapely.ops import nearest_points

from config import DATA_DIR


def load_geojson_file(filename: str) -> dict:
    path = DATA_DIR / filename
    with open(path) as f:
        return json.load(f)


def load_all_geojson() -> dict:
    """Load all layers from sample GeoJSON files."""
    assets_path = DATA_DIR / "assets.json"
    with open(assets_path) as f:
        assets = json.load(f)

    return {
        "zones": load_geojson_file("evacuation_zones.geojson"),
        "shelters": load_geojson_file("shelters.geojson"),
        "facilities": load_geojson_file("facilities.geojson"),
        "hazards": load_geojson_file("hazard_events.geojson"),
        "roads": load_geojson_file("road_network.geojson"),
        "assets": assets,
        "road_closures": [],
    }


def features_to_gdf(geojson: dict) -> gpd.GeoDataFrame:
    if not geojson.get("features"):
        return gpd.GeoDataFrame()
    return gpd.GeoDataFrame.from_features(geojson["features"], crs="EPSG:4326")


def _json_safe(val):
    """Convert numpy/pandas types to native Python for JSON serialization."""
    import numpy as np

    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    if isinstance(val, dict):
        return {k: _json_safe(v) for k, v in val.items()}
    if isinstance(val, (list, tuple)):
        return [_json_safe(v) for v in val]
    return val


def point_in_zones(lng: float, lat: float, zones_geojson: dict) -> dict | None:
    """Return the zone containing a point, or None."""
    pt = Point(lng, lat)
    gdf = features_to_gdf(zones_geojson)
    for _, row in gdf.iterrows():
        if row.geometry.contains(pt):
            props = {k: _json_safe(v) for k, v in row.items() if k != "geometry"}
            return props
    return None


def nearest_shelter(lng: float, lat: float, shelters_geojson: dict) -> dict | None:
    """Find nearest shelter to a point."""
    pt = Point(lng, lat)
    gdf = features_to_gdf(shelters_geojson)
    if gdf.empty:
        return None

    gdf["_dist"] = gdf.geometry.distance(pt)
    nearest = gdf.loc[gdf["_dist"].idxmin()]
    props = {k: _json_safe(v) for k, v in nearest.items() if k not in ("geometry", "_dist")}
    coords = nearest.geometry.coords[0]
    props["lng"] = coords[0]
    props["lat"] = coords[1]
    props["distance_km"] = round(float(nearest["_dist"]) * 111.0, 2)
    return props


def haversine_km(lng1: float, lat1: float, lng2: float, lat2: float) -> float:
    """Approximate distance in km between two WGS84 points."""
    import math

    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlng / 2) ** 2
    )
    return r * 2 * math.asin(math.sqrt(a))


def estimate_travel_minutes(lng1: float, lat1: float, lng2: float, lat2: float, speed_kmh: float = 40.0) -> float:
    """Estimate travel time using haversine distance and average speed."""
    dist = haversine_km(lng1, lat1, lng2, lat2)
    return round((dist / speed_kmh) * 60, 1)


def zone_centroids(zones_geojson: dict) -> list[dict]:
    """Return centroids of evacuation zones for demand analysis."""
    gdf = features_to_gdf(zones_geojson)
    results = []
    for _, row in gdf.iterrows():
        c = row.geometry.centroid
        props = {k: v for k, v in row.items() if k != "geometry"}
        props["lng"] = c.x
        props["lat"] = c.y
        results.append(props)
    return results


def apply_scenario_overrides(base_data: dict, scenario_data: dict) -> dict:
    """Merge scenario overrides onto base data."""
    merged = json.loads(json.dumps(base_data))
    if "zones" in scenario_data:
        merged["zones"] = scenario_data["zones"]
    if "shelters" in scenario_data:
        merged["shelters"] = scenario_data["shelters"]
    if "road_closures" in scenario_data:
        merged["road_closures"] = scenario_data["road_closures"]
    if "assets" in scenario_data:
        merged["assets"] = scenario_data["assets"]
    return merged
