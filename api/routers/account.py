"""Account and portfolio endpoints."""

from fastapi import APIRouter
from market.broker import Broker
from market.data_provider import get_market_conditions

router = APIRouter(prefix="/api/account", tags=["account"])
_broker = Broker()


@router.get("")
def get_account():
    return _broker.get_account()


@router.get("/positions")
def get_positions():
    return _broker.get_positions()


@router.get("/market")
def get_market():
    return get_market_conditions()
