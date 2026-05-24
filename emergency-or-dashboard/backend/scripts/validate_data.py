"""Validate sample GeoJSON datasets without requiring PostGIS."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import geopandas as gpd
from config import DATA_DIR


REQUIRED_FILES = [
    "evacuation_zones.geojson",
    "shelters.geojson",
    "facilities.geojson",
    "hazard_events.geojson",
    "road_network.geojson",
    "assets.json",
]


def validate() -> dict:
    results = {"files": {}, "valid": True}

    for filename in REQUIRED_FILES:
        path = DATA_DIR / filename
        entry = {"exists": path.exists(), "valid": False, "count": 0}

        if not path.exists():
            results["valid"] = False
            results["files"][filename] = entry
            continue

        if filename.endswith(".geojson"):
            gdf = gpd.read_file(path)
            entry["count"] = len(gdf)
            entry["valid"] = len(gdf) > 0 and gdf.crs is not None
            entry["geometry_types"] = list(gdf.geometry.geom_type.unique())
        else:
            with open(path) as f:
                data = json.load(f)
            entry["count"] = len(data)
            entry["valid"] = len(data) > 0

        if not entry["valid"]:
            results["valid"] = False
        results["files"][filename] = entry

    return results


if __name__ == "__main__":
    report = validate()
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["valid"] else 1)
