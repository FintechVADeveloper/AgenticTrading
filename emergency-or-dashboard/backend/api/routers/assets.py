"""Asset inventory CRUD API."""

import uuid

from fastapi import APIRouter, HTTPException

from models.schemas import AssetCreate, AssetResponse, AssetUpdate
from services.scenario import get_scenario, update_scenario_data
from services.spatial import load_all_geojson

router = APIRouter(prefix="/api/assets", tags=["assets"])


def _get_assets(scenario_id: str | None = None) -> list[dict]:
    if scenario_id:
        scenario = get_scenario(scenario_id)
        if scenario:
            return scenario.data.get("assets", [])
    return load_all_geojson().get("assets", [])


def _save_assets(assets: list[dict], scenario_id: str | None = None):
    if scenario_id:
        update_scenario_data(scenario_id, {"assets": assets})
    else:
        # Update baseline in memory file
        from config import DATA_DIR
        import json
        path = DATA_DIR / "assets.json"
        with open(path, "w") as f:
            json.dump(assets, f, indent=2)


@router.get("", response_model=list[AssetResponse])
def list_assets(scenario_id: str | None = None):
    return _get_assets(scenario_id)


@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset(asset_id: str, scenario_id: str | None = None):
    assets = _get_assets(scenario_id)
    asset = next((a for a in assets if a["id"] == asset_id), None)
    if not asset:
        raise HTTPException(404, "Asset not found")
    return asset


@router.post("", response_model=AssetResponse)
def create_asset(payload: AssetCreate, scenario_id: str | None = None):
    assets = _get_assets(scenario_id)
    asset = {"id": f"asset-{uuid.uuid4().hex[:8]}", **payload.model_dump()}
    assets.append(asset)
    _save_assets(assets, scenario_id)
    return asset


@router.put("/{asset_id}", response_model=AssetResponse)
def update_asset(asset_id: str, payload: AssetUpdate, scenario_id: str | None = None):
    assets = _get_assets(scenario_id)
    idx = next((i for i, a in enumerate(assets) if a["id"] == asset_id), None)
    if idx is None:
        raise HTTPException(404, "Asset not found")
    updates = payload.model_dump(exclude_none=True)
    assets[idx].update(updates)
    _save_assets(assets, scenario_id)
    return assets[idx]


@router.delete("/{asset_id}")
def delete_asset(asset_id: str, scenario_id: str | None = None):
    assets = _get_assets(scenario_id)
    new_assets = [a for a in assets if a["id"] != asset_id]
    if len(new_assets) == len(assets):
        raise HTTPException(404, "Asset not found")
    _save_assets(new_assets, scenario_id)
    return {"status": "deleted", "id": asset_id}
