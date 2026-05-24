"""Routing and isochrone services."""

import httpx

from config import OSRM_URL, USE_OSRM
from services.spatial import estimate_travel_minutes, haversine_km


async def get_route_duration_minutes(
    origin: tuple[float, float],
    destination: tuple[float, float],
) -> float:
    """Get travel duration in minutes. Uses OSRM if available, else haversine estimate."""
    if USE_OSRM:
        try:
            lng1, lat1 = origin
            lng2, lat2 = destination
            url = f"{OSRM_URL}/route/v1/driving/{lng1},{lat1};{lng2},{lat2}"
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(url, params={"overview": "false"})
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("code") == "Ok" and data.get("routes"):
                        return round(data["routes"][0]["duration"] / 60, 1)
        except Exception:
            pass

    return estimate_travel_minutes(origin[0], origin[1], destination[0], destination[1])


def compute_isochrone_circles(
    center_lng: float,
    center_lat: float,
    thresholds_min: list[float],
    speed_kmh: float = 40.0,
) -> list[dict]:
    """Generate approximate isochrone circles as GeoJSON polygons."""
    import math

    features = []
    for minutes in thresholds_min:
        radius_km = (speed_kmh / 60) * minutes
        # Approximate circle as 32-point polygon
        coords = []
        for i in range(33):
            angle = 2 * math.pi * i / 32
            dlat = (radius_km / 111.0) * math.cos(angle)
            dlng = (radius_km / (111.0 * math.cos(math.radians(center_lat)))) * math.sin(angle)
            coords.append([center_lng + dlng, center_lat + dlat])

        features.append({
            "type": "Feature",
            "properties": {"minutes": minutes, "center": [center_lng, center_lat]},
            "geometry": {"type": "Polygon", "coordinates": [coords]},
        })

    return features


async def shelter_reach_analysis(
    shelters_geojson: dict,
    zones_geojson: dict,
    max_minutes: float = 15.0,
) -> dict:
    """Analyze which zone centroids are within max travel time of a shelter."""
    from services.spatial import features_to_gdf, zone_centroids

    centroids = zone_centroids(zones_geojson)
    shelters_gdf = features_to_gdf(shelters_geojson)

    covered = []
    uncovered = []

    for zone in centroids:
        lng, lat = zone["lng"], zone["lat"]
        min_time = float("inf")
        nearest_id = None

        for _, shelter in shelters_gdf.iterrows():
            slng, slat = shelter.geometry.coords[0]
            travel = await get_route_duration_minutes((lng, lat), (slng, slat))
            if travel < min_time:
                min_time = travel
                nearest_id = shelter.get("id")

        entry = {**zone, "nearest_shelter_id": nearest_id, "travel_minutes": min_time}
        if min_time <= max_minutes:
            covered.append(entry)
        else:
            uncovered.append(entry)

    total = len(centroids)
    coverage_pct = round((len(covered) / total * 100) if total else 0, 1)

    return {
        "max_minutes": max_minutes,
        "coverage_pct": coverage_pct,
        "covered": covered,
        "uncovered": uncovered,
    }
