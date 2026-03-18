"""Account and portfolio endpoints."""

from fastapi import APIRouter
from market.broker import Broker

router = APIRouter(prefix="/api/account", tags=["account"])
_broker = Broker()


@router.get("")
def get_account():
    return _broker.get_account()


@router.get("/positions")
def get_positions():
    return _broker.get_positions()
