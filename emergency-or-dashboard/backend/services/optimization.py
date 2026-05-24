"""Shelter placement optimization heuristics."""

import uuid

from services.spatial import (
    estimate_travel_minutes,
    features_to_gdf,
    haversine_km,
    zone_centroids,
)


def suggest_shelter_locations(
    zones_geojson: dict,
    shelters_geojson: dict,
    hazards_geojson: dict,
    num_suggestions: int = 3,
    max_travel_minutes: float = 15.0,
) -> dict:
    """
    Greedy p-median-style heuristic: suggest new shelter locations
    near uncovered zone centroids weighted by population and hazard density.
    """
    centroids = zone_centroids(zones_geojson)
    shelters_gdf = features_to_gdf(shelters_geojson)
    hazards_gdf = features_to_gdf(hazards_geojson)

    # Score each centroid by coverage gap
    uncovered = []
    for zone in centroids:
        lng, lat = zone["lng"], zone["lat"]
        min_time = float("inf")
        for _, shelter in shelters_gdf.iterrows():
            slng, slat = shelter.geometry.coords[0]
            t = estimate_travel_minutes(lng, lat, slng, slat)
            min_time = min(min_time, t)
        if min_time > max_travel_minutes:
            hazard_weight = 0
            if not hazards_gdf.empty:
                for _, h in hazards_gdf.iterrows():
                    hlng, hlat = h.geometry.coords[0]
                    dist = haversine_km(lng, lat, hlng, hlat)
                    if dist < 2.0:
                        hazard_weight += h.get("severity", 1)
            uncovered.append({
                **zone,
                "gap_minutes": min_time,
                "score": zone.get("population", 0) + hazard_weight * 500,
            })

    uncovered.sort(key=lambda x: x["score"], reverse=True)

    suggestions = []
    existing_coords = [
        shelter.geometry.coords[0] for _, shelter in shelters_gdf.iterrows()
    ]

    for candidate in uncovered[: num_suggestions * 2]:
        lng, lat = candidate["lng"], candidate["lat"]
        # Avoid placing too close to existing shelters
        too_close = any(
            haversine_km(lng, lat, slng, slat) < 1.0 for slng, slat in existing_coords
        )
        if too_close:
            continue

        est_coverage = min(100.0, candidate.get("gap_minutes", 20) / max_travel_minutes * 50 + 50)
        suggestions.append({
            "id": f"suggested-{uuid.uuid4().hex[:8]}",
            "name": f"Suggested Shelter near {candidate.get('name', 'Zone')}",
            "lng": lng,
            "lat": lat,
            "estimated_population_served": candidate.get("population", 0),
            "score": candidate.get("score", 0),
            "rationale": f"Covers gap of {candidate.get('gap_minutes', 0):.0f} min travel time; population {candidate.get('population', 0)}",
            "estimated_coverage_improvement_pct": round(est_coverage, 1),
        })
        existing_coords.append((lng, lat))
        if len(suggestions) >= num_suggestions:
            break

    # Coverage before/after estimate
    total = len(centroids)
    covered_before = sum(
        1 for z in centroids
        if min(
            estimate_travel_minutes(z["lng"], z["lat"], slng, slat)
            for slng, slat in existing_coords[: len(shelters_gdf)]
        ) <= max_travel_minutes
    ) if total else 0

    all_shelter_coords = existing_coords
    covered_after = sum(
        1 for z in centroids
        if min(
            estimate_travel_minutes(z["lng"], z["lat"], slng, slat)
            for slng, slat in all_shelter_coords
        ) <= max_travel_minutes
    ) if total else 0

    return {
        "suggestions": suggestions,
        "coverage_before_pct": round((covered_before / total * 100) if total else 0, 1),
        "coverage_after_est_pct": round((covered_after / total * 100) if total else 0, 1),
    }


def compare_scenario_kpis(baseline_kpis: dict, proposed_kpis: dict) -> dict:
    """Compute KPI differences between two scenarios."""
    diff = {}
    all_keys = set(baseline_kpis.keys()) | set(proposed_kpis.keys())
    for key in all_keys:
        b = baseline_kpis.get(key)
        p = proposed_kpis.get(key)
        if isinstance(b, (int, float)) and isinstance(p, (int, float)):
            diff[key] = {"baseline": b, "proposed": p, "delta": round(p - b, 2) if isinstance(p, float) else p - b}
        else:
            diff[key] = {"baseline": b, "proposed": p}
    return diff
