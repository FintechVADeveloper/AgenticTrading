#!/usr/bin/env bash
# Development mode: run backend and frontend separately with hot reload
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

pip install -q -r backend/requirements.txt

# Ensure baseline scenario
mkdir -p backend/scenarios
python3 -c "
import sys; sys.path.insert(0, 'backend')
from services.scenario import save_scenario, get_scenario
from models.schemas import ScenarioCreate
if not get_scenario('baseline'):
    save_scenario(ScenarioCreate(name='Baseline', description='Default configuration'))
"

# Start backend in background
cd backend
python3 -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
cd ..

# Start frontend
cd frontend
if [ ! -d "node_modules" ]; then npm install; fi
npm run dev &
FRONTEND_PID=$!

echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5173"
echo "Press Ctrl+C to stop"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
