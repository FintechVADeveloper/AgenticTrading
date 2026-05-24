"""Pydantic schemas for API request/response."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class KPIResponse(BaseModel):
    zone_count: int = 0
    mandatory_zones: int = 0
    advisory_zones: int = 0
    total_population_at_risk: int = 0
    mandatory_population: int = 0
    total_shelter_capacity: int = 0
    total_shelter_occupancy: int = 0
    shelter_utilization_pct: float = 0.0
    shelter_count: int = 0
    facility_count: int = 0
    asset_count: int = 0
    hazard_event_count: int = 0
    avg_travel_time_min: Optional[float] = None
    coverage_gap_pct: Optional[float] = None


class ScenarioCreate(BaseModel):
    name: str
    description: str = ""
    zones: list[dict] = Field(default_factory=list)
    shelters: list[dict] = Field(default_factory=list)
    road_closures: list[str] = Field(default_factory=list)


class ScenarioResponse(BaseModel):
    id: str
    name: str
    description: str = ""
    is_baseline: bool = False
    data: dict = Field(default_factory=dict)
    kpis: dict = Field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ScenarioCompareResponse(BaseModel):
    baseline: ScenarioResponse
    proposed: ScenarioResponse
    kpi_diff: dict[str, Any]


class AssetCreate(BaseModel):
    name: str
    type: str = "supply"
    category: str = "general"
    facility_id: Optional[str] = None
    status: str = "available"
    quantity: int = 1


class AssetUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    category: Optional[str] = None
    facility_id: Optional[str] = None
    status: Optional[str] = None
    quantity: Optional[int] = None


class AssetResponse(BaseModel):
    id: str
    name: str
    type: str
    category: str
    facility_id: Optional[str] = None
    status: str
    quantity: int


class OptimizationRequest(BaseModel):
    num_suggestions: int = 3
    max_travel_minutes: float = 15.0


class OptimizationResponse(BaseModel):
    suggestions: list[dict]
    coverage_before_pct: float
    coverage_after_est_pct: float


class GeocodeRequest(BaseModel):
    address: str


class GeocodeResponse(BaseModel):
    address: str
    lat: float
    lng: float
    zone: Optional[dict] = None
    nearest_shelter: Optional[dict] = None


class ChatMessage(BaseModel):
    message: str
    scenario_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    highlights: list[dict] = Field(default_factory=list)
    tool_calls: list[str] = Field(default_factory=list)


class MapHighlight(BaseModel):
    type: str
    ids: list[str] = Field(default_factory=list)
    layer: str = ""
