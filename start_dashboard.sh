#!/usr/bin/env bash
# Start the AgenticTrading Dashboard
#
# Usage:
#   ./start_dashboard.sh [--build]          # API only (no trading)
#   ./start_dashboard.sh --build --trade    # Build + full trading day with live dashboard
#   ./start_dashboard.sh --trade --scan     # Single scan with live dashboard

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

BUILD=0
TRADE=0
SCAN_FLAG=""

for arg in "$@"; do
  case $arg in
    --build) BUILD=1 ;;
    --trade) TRADE=1 ;;
    --scan)  SCAN_FLAG="--scan" ;;
  esac
done

# Build React app if requested or dist doesn't exist
if [[ "$BUILD" == "1" ]] || [[ ! -d "dashboard/dist" ]]; then
  echo ">>> Building React dashboard..."
  cd dashboard
  npm install
  npm run build
  cd ..
  echo ">>> Build complete."
fi

echo ""
echo "  Dashboard → http://localhost:8000"
echo "  API docs  → http://localhost:8000/docs"
echo ""

if [[ "$TRADE" == "1" ]]; then
  # Run trading system + API server in one process (shared in-memory event bus)
  echo ">>> Starting trading system with live dashboard API..."
  python main.py --with-api $SCAN_FLAG
else
  # Dashboard / API only (no trading, useful for reviewing past data)
  echo ">>> Starting dashboard API only (no trading)..."
  python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
fi
