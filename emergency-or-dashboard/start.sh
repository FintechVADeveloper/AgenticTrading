#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "==> Emergency OR Dashboard startup"

# Backend setup
pip install -q -r backend/requirements.txt

# Create baseline scenario if needed
mkdir -p backend/scenarios
python3 -c "
import sys; sys.path.insert(0, 'backend')
from services.scenario import save_scenario, get_scenario
from models.schemas import ScenarioCreate
if not get_scenario('baseline'):
    save_scenario(ScenarioCreate(name='Baseline', description='Default configuration'))
print('Baseline scenario ready')
"

# Frontend setup
if [ ! -d "frontend/node_modules" ]; then
  echo "Installing frontend dependencies..."
  cd frontend && npm install && cd ..
fi

# Build frontend for production serving
echo "Building frontend..."
cd frontend && npm run build && cd ..

# Start backend (serves API + built frontend)
echo "Starting API server on http://localhost:8000"
cd backend
exec python3 -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
