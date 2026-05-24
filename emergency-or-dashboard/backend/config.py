"""Application configuration."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
SCENARIOS_DIR = BASE_DIR / "scenarios"
SCENARIOS_DIR.mkdir(exist_ok=True)

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://emergency:emergency@localhost:5432/emergency_db",
)
DATABASE_URL_SYNC = os.getenv(
    "DATABASE_URL_SYNC",
    "postgresql://emergency:emergency@localhost:5432/emergency_db",
)

OSRM_URL = os.getenv("OSRM_URL", "http://localhost:5000")
USE_OSRM = os.getenv("USE_OSRM", "false").lower() == "true"

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Pilot region center (South Florida sample)
MAP_CENTER = [-80.200, 25.755]
MAP_ZOOM = 12

# Default isochrone thresholds (minutes)
ISOCHRONE_THRESHOLDS = [5, 10, 15, 20]
