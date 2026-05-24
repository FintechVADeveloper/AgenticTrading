"""Public resident-facing API."""

from fastapi import APIRouter, HTTPException

from models.schemas import GeocodeRequest, GeocodeResponse
from services.spatial import load_all_geojson, nearest_shelter, point_in_zones

router = APIRouter(prefix="/api/public", tags=["public"])

# Sample address → coordinate lookup for demo (pilot region)
DEMO_ADDRESSES = {
    "100 coastal highway": (-80.205, 25.785),
    "200 main street": (-80.200, 25.750),
    "300 north avenue": (-80.200, 25.770),
    "450 west boulevard": (-80.250, 25.745),
    "120 east drive": (-80.150, 25.755),
}


@router.post("/lookup", response_model=GeocodeResponse)
def address_lookup(payload: GeocodeRequest):
    """Resident zone lookup by address (demo geocoder)."""
    data = load_all_geojson()
    key = payload.address.lower().strip()

    coords = DEMO_ADDRESSES.get(key)
    if not coords:
        # Try partial match
        for addr, c in DEMO_ADDRESSES.items():
            if key in addr or addr in key:
                coords = c
                break

    if not coords:
        raise HTTPException(
            404,
            "Address not found in pilot region. Try: '100 Coastal Highway', '200 Main Street', "
            "'300 North Avenue', '450 West Boulevard', or '120 East Drive'.",
        )

    lng, lat = coords
    zone = point_in_zones(lng, lat, data.get("zones", {}))
    shelter = nearest_shelter(lng, lat, data.get("shelters", {}))

    return GeocodeResponse(
        address=payload.address,
        lat=lat,
        lng=lng,
        zone=zone,
        nearest_shelter=shelter,
    )


@router.get("/zones")
def public_zones():
    """Read-only evacuation zones for residents."""
    data = load_all_geojson()
    zones = data.get("zones", {}).get("features", [])
    return [
        {
            "id": f["properties"]["id"],
            "name": f["properties"]["name"],
            "level": f["properties"]["level"],
            "status": f["properties"].get("status", "active"),
        }
        for f in zones
    ]


@router.get("/shelters")
def public_shelters():
    """Read-only shelter list for residents."""
    data = load_all_geojson()
    shelters = data.get("shelters", {}).get("features", [])
    return [
        {
            "id": f["properties"]["id"],
            "name": f["properties"]["name"],
            "capacity": f["properties"].get("capacity", 0),
            "occupancy": f["properties"].get("occupancy", 0),
            "accessibility": f["properties"].get("accessibility", True),
            "status": f["properties"].get("status", "available"),
            "coordinates": f["geometry"]["coordinates"],
        }
        for f in shelters
    ]
