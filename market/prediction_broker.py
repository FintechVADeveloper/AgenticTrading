"""Prediction market broker adapter (simulation-first)."""

from __future__ import annotations

from datetime import datetime

from market.prediction_data_provider import get_prediction_quote, get_prediction_markets
from utils.logger import get_logger
from utils.risk_manager import can_agent_trade, check_post_trade_thresholds
from utils.state_manager import (
    increment_cumulative_pnl,
    increment_daily_metrics,
    log_trade,
    update_daily_state,
)

logger = get_logger("prediction_broker")


class PredictionBroker:
    """Prediction-market execution adapter with simulated fills."""

    def __init__(self):
        self._cash = 50_000.0
        self._positions: dict[str, dict] = {}

    def get_markets(self, category: str | None = None) -> dict:
        return get_prediction_markets(category)

    def get_positions(self) -> list[dict]:
        return [{"market_id": mid, **pos} for mid, pos in self._positions.items()]

    def get_account(self) -> dict:
        market_value = 0.0
        for market_id, pos in self._positions.items():
            quote = get_prediction_quote(market_id)
            mark = quote["yes_price"] if pos["outcome"] == "YES" else quote["no_price"]
            market_value += float(pos["qty"]) * float(mark)
        return {
            "cash": self._cash,
            "portfolio_value": self._cash + market_value,
            "buying_power": self._cash,
            "simulation": True,
            "market_type": "prediction",
        }

    def place_order(
        self,
        market_id: str,
        outcome: str,
        qty: float,
        side: str,
        strategy: str = "prediction",
        reason: str = "",
    ) -> dict:
        quote = get_prediction_quote(market_id)
        outcome_key = "yes_price" if outcome.upper() == "YES" else "no_price"
        price = float(quote[outcome_key])
        notional = float(qty) * price

        allowed, reason_block = can_agent_trade(strategy, order_notional=notional if side.lower() == "buy" else 0.0)
        if not allowed:
            return {
                "market_id": market_id,
                "outcome": outcome.upper(),
                "qty": qty,
                "side": side.lower(),
                "strategy": strategy,
                "status": "rejected",
                "error": reason_block,
                "simulation": True,
                "market_type": "prediction",
            }

        realized_pnl = 0.0
        market_pos = self._positions.get(market_id)
        if side.lower() == "buy":
            cost = notional
            if cost > self._cash:
                return {
                    "market_id": market_id,
                    "outcome": outcome.upper(),
                    "qty": qty,
                    "side": "buy",
                    "strategy": strategy,
                    "status": "rejected",
                    "error": "Insufficient cash",
                    "simulation": True,
                    "market_type": "prediction",
                }
            self._cash -= cost
            if market_pos and market_pos.get("outcome") == outcome.upper():
                old_qty = float(market_pos["qty"])
                new_qty = old_qty + float(qty)
                market_pos["avg_price"] = ((old_qty * float(market_pos["avg_price"])) + cost) / new_qty
                market_pos["qty"] = new_qty
            else:
                self._positions[market_id] = {
                    "outcome": outcome.upper(),
                    "qty": float(qty),
                    "avg_price": price,
                    "current_price": price,
                    "strategy": strategy,
                }
        else:
            if not market_pos or float(market_pos.get("qty", 0)) < float(qty):
                return {
                    "market_id": market_id,
                    "outcome": outcome.upper(),
                    "qty": qty,
                    "side": "sell",
                    "strategy": strategy,
                    "status": "rejected",
                    "error": "Insufficient position quantity",
                    "simulation": True,
                    "market_type": "prediction",
                }
            self._cash += notional
            realized_pnl = (price - float(market_pos["avg_price"])) * float(qty)
            remaining = float(market_pos["qty"]) - float(qty)
            if remaining <= 0:
                self._positions.pop(market_id, None)
            else:
                market_pos["qty"] = remaining

        result = {
            "market_id": market_id,
            "symbol": market_id,
            "outcome": outcome.upper(),
            "qty": float(qty),
            "side": side.lower(),
            "type": "prediction_contract",
            "strategy": strategy,
            "reason": reason,
            "submitted_at": datetime.now().isoformat(),
            "order_id": f"PRED-SIM-{datetime.now().timestamp():.0f}",
            "status": "filled",
            "filled_avg_price": price,
            "notional": notional,
            "realized_pnl_delta": realized_pnl,
            "simulation": True,
            "market_type": "prediction",
        }

        log_trade(result)
        increment_daily_metrics(strategy, notional_delta=notional, pnl_delta=realized_pnl)
        if realized_pnl:
            increment_cumulative_pnl(realized_pnl)
        update_daily_state({"prediction_positions": {p["market_id"]: p for p in self.get_positions()}})
        check_post_trade_thresholds(strategy)
        return result
