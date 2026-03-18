"""Trade history endpoints."""

from fastapi import APIRouter
from utils.state_manager import get_today_trades, get_daily_state

router = APIRouter(prefix="/api/trades", tags=["trades"])


@router.get("")
def get_trades():
    return get_today_trades()


@router.get("/state")
def get_state():
    return get_daily_state()
