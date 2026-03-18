#!/usr/bin/env bash
# Start the AgenticTrading Dashboard
# Usage: ./start_dashboard.sh [--build]

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Build React app if requested or dist doesn't exist
if [[ "$1" == "--build" ]] || [[ ! -d "dashboard/dist" ]]; then
  echo ">>> Building React dashboard..."
  cd dashboard
  npm install
  npm run build
  cd ..
  echo ">>> Build complete."
fi

echo ">>> Starting FastAPI server at http://localhost:8000"
echo ">>> Dashboard: http://localhost:8000"
echo ">>> API docs:  http://localhost:8000/docs"
echo ""

# Run from project root so Python path resolves
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
