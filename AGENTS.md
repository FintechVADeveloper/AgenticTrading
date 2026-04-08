# AGENTS.md

## Cursor Cloud specific instructions

### Overview

AgenticTrading is a multi-agent AI trading system with two main components:

1. **FastAPI backend** (`api/`) — REST API + WebSocket server serving the dashboard and trading data
2. **React dashboard** (`dashboard/`) — Vite + TypeScript + Tailwind frontend, built to static files served by FastAPI

No database is required — all state is persisted as JSON files in `data/` subdirectories. No Docker needed.

### Running the API server (dashboard-only mode)

```bash
python3 -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Dashboard is served at `http://localhost:8000`, API docs at `http://localhost:8000/docs`.

### Key caveats

- Use `python3` not `python` — the environment does not alias `python` to `python3`.
- The broker module has a built-in **simulation fallback** when no Alpaca API keys are provided. The `/api/account` endpoint will return `{"error": "...unauthorized..."}` but all other endpoints work normally.
- The trading engine (`python3 main.py`) requires `ANTHROPIC_API_KEY` to function. Without it, the dashboard still works in read-only mode showing historical data.
- The React dashboard must be built (`cd dashboard && npm run build`) before FastAPI can serve it. The build output goes to `dashboard/dist/`.
- No ESLint or Python linter is configured. TypeScript type-checking is available via `cd dashboard && npx tsc --noEmit`.
- The `/api/account/market` endpoint may return an error outside market hours or when yfinance has issues — this is expected behavior.

### Lint / type-check

- **TypeScript**: `cd dashboard && npx tsc --noEmit`
- **Python**: No linter configured; verify imports with `python3 -c "import api.main"` from the project root.

### Testing

No automated test suite exists. Manual testing is done by running the API server and verifying endpoints via `curl` or the Swagger UI at `/docs`.
