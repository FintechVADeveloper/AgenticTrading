"""Learning state and historical reports endpoints."""

import json
from pathlib import Path
from fastapi import APIRouter
from utils.state_manager import get_learning_state
import config

router = APIRouter(prefix="/api/learning", tags=["learning"])


@router.get("")
def get_learning():
    return get_learning_state()


@router.get("/reports")
def get_reports():
    """Return list of available daily report summaries."""
    reports_dir = Path(config.REPORTS_DIR)
    reports = []
    for f in sorted(reports_dir.glob("report_*.json"), reverse=True)[:30]:
        try:
            data = json.loads(f.read_text())
            analysis = data.get("analysis", {})
            reports.append({
                "date": analysis.get("date", f.stem.replace("report_", "")),
                "summary": analysis.get("summary", ""),
                "total_pnl": analysis.get("total_pnl", 0),
                "win_rate": analysis.get("win_rate", 0),
                "trade_count": len(data.get("trades", [])),
            })
        except Exception:
            pass
    return reports


@router.get("/reports/{report_date}")
def get_report(report_date: str):
    """Return full report for a specific date (YYYY-MM-DD)."""
    path = Path(config.REPORTS_DIR) / f"report_{report_date}.json"
    if not path.exists():
        return {"error": "Report not found"}
    return json.loads(path.read_text())
