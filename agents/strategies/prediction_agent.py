"""Prediction market strategy agent.

Focuses on event-driven markets across weather, sports, and politics.
"""

from __future__ import annotations

import json

from agents.strategies.base_strategy import BaseStrategyAgent
from market.prediction_broker import PredictionBroker
from market.prediction_data_provider import get_prediction_markets, get_prediction_quote


class PredictionAgent(BaseStrategyAgent):
    name = "prediction"
    description = "Event-contract trader for weather, sports, and politics markets"

    def __init__(self, broker, watchlist: list[str]):  # noqa: ARG002
        super().__init__(broker, watchlist=[])
        self.prediction_broker = PredictionBroker()

    @property
    def system_prompt(self) -> str:
        return """
You are an expert prediction market trader.

## Mandate
- Trade event contracts in weather, sports, and politics markets.
- Prioritise risk-adjusted opportunities where implied probability appears mispriced.
- Keep turnover disciplined; avoid overtrading thin markets.

## Position rules
- Daily notional, profit-target, and loss-limit controls are hard stops.
- Prefer contracts with spread <= 0.04.
- Avoid concentrated single-market risk.

## Output
After analysis and any actions, output strict JSON:
{
  "summary": "...",
  "signals": [{"symbol":"market_id","direction":"long/neutral","conviction":0-10,"reason":"..."}],
  "actions": [{"type":"buy/sell/skip","symbol":"market_id","qty":1,"reason":"..."}],
  "market_assessment":"..."
}
""".strip()

    def _build_tools(self) -> list[dict]:
        return [
            {
                "name": "get_prediction_markets",
                "description": "List available prediction markets and current simulated quotes.",
                "input_schema": {
                    "type": "object",
                    "properties": {"category": {"type": "string"}},
                },
            },
            {
                "name": "get_prediction_quote",
                "description": "Get latest quote for a prediction market contract.",
                "input_schema": {
                    "type": "object",
                    "properties": {"market_id": {"type": "string"}},
                    "required": ["market_id"],
                },
            },
            {
                "name": "get_prediction_account",
                "description": "Get prediction portfolio cash/equity snapshot.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "get_prediction_positions",
                "description": "Get all open prediction positions.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "place_prediction_buy",
                "description": "Buy YES/NO contracts for a prediction market.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "market_id": {"type": "string"},
                        "outcome": {"type": "string", "description": "YES or NO"},
                        "qty": {"type": "number"},
                        "reason": {"type": "string"},
                    },
                    "required": ["market_id", "outcome", "qty"],
                },
            },
            {
                "name": "place_prediction_sell",
                "description": "Sell YES/NO contracts for a prediction market.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "market_id": {"type": "string"},
                        "outcome": {"type": "string", "description": "YES or NO"},
                        "qty": {"type": "number"},
                        "reason": {"type": "string"},
                    },
                    "required": ["market_id", "outcome", "qty"],
                },
            },
        ]

    def _dispatch_tool(self, tool_name: str, tool_input: dict):
        handlers = {
            "get_prediction_markets": lambda i: get_prediction_markets(i.get("category")),
            "get_prediction_quote": lambda i: get_prediction_quote(i["market_id"]),
            "get_prediction_account": lambda i: self.prediction_broker.get_account(),
            "get_prediction_positions": lambda i: self.prediction_broker.get_positions(),
            "place_prediction_buy": lambda i: self.prediction_broker.place_order(
                market_id=i["market_id"],
                outcome=i["outcome"],
                qty=float(i["qty"]),
                side="buy",
                strategy=self.name,
                reason=i.get("reason", ""),
            ),
            "place_prediction_sell": lambda i: self.prediction_broker.place_order(
                market_id=i["market_id"],
                outcome=i["outcome"],
                qty=float(i["qty"]),
                side="sell",
                strategy=self.name,
                reason=i.get("reason", ""),
            ),
        }
        handler = handlers.get(tool_name)
        if not handler:
            return {"error": f"Unknown tool: {tool_name}"}
        try:
            return handler(tool_input)
        except Exception as exc:
            self.logger.error("Tool %s error: %s", tool_name, exc)
            return {"error": str(exc)}

    def _build_initial_prompt(self, state: dict, learning: dict, market: dict) -> str:
        perf = learning.get("strategy_performance", {}).get(self.name, {})
        return f"""
You are the prediction markets agent.

## Daily state
- Trade count: {state.get("trade_count", 0)}
- Prediction realized P&L today: ${state.get("agent_pnl", {}).get(self.name, 0.0):.2f}
- Daily notional used: ${state.get("agent_notional", {}).get(self.name, 0.0):,.2f}

## Macro market context
{json.dumps(market, indent=2)}

## Historical strategy performance
{json.dumps(perf, indent=2)}

Analyze available markets and decide whether to buy/sell/skip.
Use the prediction tools and then return strict JSON output.
""".strip()
