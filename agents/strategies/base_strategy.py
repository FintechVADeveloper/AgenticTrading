"""Base class for all strategy agents.

Each strategy agent is backed by a Claude model with a tailored system prompt and
a set of tools it can call (market data, broker actions).  The agent runs an
agentic loop until it produces a structured decision.
"""

import json
from abc import ABC, abstractmethod
from typing import Any

import anthropic

import config
from market.broker import Broker
from market.data_provider import (
    get_quote,
    get_ohlcv,
    get_technical_indicators,
    get_options_chain,
    get_market_conditions,
)
from utils.logger import get_logger
from utils.state_manager import get_daily_state, record_signal, get_learning_state
import utils.event_bus as bus


class BaseStrategyAgent(ABC):
    """Abstract strategy agent backed by Claude with tool use."""

    name: str = "base"
    description: str = "Abstract base strategy"

    def __init__(self, broker: Broker, watchlist: list[str]):
        self.broker = broker
        self.watchlist = watchlist
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self.logger = get_logger(f"strategy.{self.name}")
        self._tools = self._build_tools()

    # ── To implement ──────────────────────────────────────────────────────────

    @property
    @abstractmethod
    def system_prompt(self) -> str:
        """Return the system prompt that defines this strategy's personality."""

    # ── Public API ────────────────────────────────────────────────────────────

    def run(self) -> dict:
        """Execute one trading session iteration and return signals + actions taken."""
        self.logger.info("Starting %s agent run", self.name)
        bus.agent_started(self.name)

        state = get_daily_state()
        learning = get_learning_state()
        market = get_market_conditions()

        initial_prompt = self._build_initial_prompt(state, learning, market)
        messages = [{"role": "user", "content": initial_prompt}]

        result = self._agentic_loop(messages)
        record_signal(self.name, result)
        self.logger.info("%s agent complete: %s", self.name, result.get("summary", ""))
        bus.agent_finished(self.name, result.get("summary", ""))
        bus.agent_decision(self.name, result)
        return result

    # ── Agentic loop ──────────────────────────────────────────────────────────

    def _agentic_loop(self, messages: list[dict], max_iterations: int = 20) -> dict:
        for iteration in range(max_iterations):
            response = self.client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=8096,
                thinking={"type": "adaptive"},
                system=self.system_prompt,
                tools=self._tools,
                messages=messages,
            )

            # Collect text and tool calls
            tool_use_blocks = [b for b in response.content if b.type == "tool_use"]
            text_blocks = [b for b in response.content if b.type == "text"]

            # Append assistant turn
            messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "end_turn":
                # Extract final decision from last text block
                final_text = text_blocks[-1].text if text_blocks else ""
                return self._parse_final_decision(final_text)

            if response.stop_reason == "tool_use":
                tool_results = []
                for tool_use in tool_use_blocks:
                    result = self._dispatch_tool(tool_use.name, tool_use.input)
                    self.logger.debug("Tool %s(%s) -> %s", tool_use.name, tool_use.input, str(result)[:200])
                    bus.agent_tool_call(self.name, tool_use.name, dict(tool_use.input), result)
                    if tool_use.name in ("place_buy_order", "place_sell_order"):
                        bus.trade_executed(self.name, result)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use.id,
                        "content": json.dumps(result, default=str),
                    })
                messages.append({"role": "user", "content": tool_results})
                continue

        return {"summary": "max_iterations_reached", "signals": [], "actions": []}

    # ── Tool dispatch ─────────────────────────────────────────────────────────

    def _dispatch_tool(self, tool_name: str, tool_input: dict) -> Any:
        handlers = {
            "get_quote": lambda i: get_quote(i["symbol"]),
            "get_technical_indicators": lambda i: get_technical_indicators(i["symbol"], i.get("period", "90d")),
            "get_ohlcv": lambda i: get_ohlcv(i["symbol"], i.get("period", "60d"), i.get("interval", "1d")),
            "get_options_chain": lambda i: get_options_chain(i["symbol"]),
            "get_market_conditions": lambda i: get_market_conditions(),
            "get_account": lambda i: self.broker.get_account(),
            "get_positions": lambda i: self.broker.get_positions(),
            "get_daily_state": lambda i: get_daily_state(),
            "place_buy_order": lambda i: self.broker.place_market_order(
                symbol=i["symbol"],
                qty=i["qty"],
                side="buy",
                strategy=self.name,
                reason=i.get("reason", ""),
            ),
            "place_sell_order": lambda i: self.broker.place_market_order(
                symbol=i["symbol"],
                qty=i["qty"],
                side="sell",
                strategy=self.name,
                reason=i.get("reason", ""),
            ),
        }
        handler = handlers.get(tool_name)
        if handler:
            try:
                return handler(tool_input)
            except Exception as exc:
                self.logger.error("Tool %s error: %s", tool_name, exc)
                return {"error": str(exc)}
        return {"error": f"Unknown tool: {tool_name}"}

    # ── Tool definitions ──────────────────────────────────────────────────────

    def _build_tools(self) -> list[dict]:
        return [
            {
                "name": "get_quote",
                "description": "Get the current market quote (price, volume) for a stock/ETF symbol.",
                "input_schema": {
                    "type": "object",
                    "properties": {"symbol": {"type": "string", "description": "Ticker symbol, e.g. AAPL"}},
                    "required": ["symbol"],
                },
            },
            {
                "name": "get_technical_indicators",
                "description": "Compute technical indicators (SMA, EMA, MACD, RSI, Bollinger Bands, ATR, volume ratio, momentum) for a symbol.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "symbol": {"type": "string"},
                        "period": {"type": "string", "description": "yfinance period string, e.g. '90d'"},
                    },
                    "required": ["symbol"],
                },
            },
            {
                "name": "get_ohlcv",
                "description": "Fetch historical OHLCV bars for a symbol.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "symbol": {"type": "string"},
                        "period": {"type": "string", "description": "e.g. '60d'"},
                        "interval": {"type": "string", "description": "e.g. '1d', '1h'"},
                    },
                    "required": ["symbol"],
                },
            },
            {
                "name": "get_options_chain",
                "description": "Fetch the nearest-expiry options chain for a symbol.",
                "input_schema": {
                    "type": "object",
                    "properties": {"symbol": {"type": "string"}},
                    "required": ["symbol"],
                },
            },
            {
                "name": "get_market_conditions",
                "description": "Get overall market conditions: VIX level, SPY trend, volatility regime.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "get_account",
                "description": "Get current account balance, portfolio value, and buying power.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "get_positions",
                "description": "Get all currently open positions.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "get_daily_state",
                "description": "Get today's trading state: trade count, open positions, realized P&L.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "place_buy_order",
                "description": "Place a market buy order for a stock or ETF.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "symbol": {"type": "string"},
                        "qty": {"type": "number", "description": "Number of shares"},
                        "reason": {"type": "string", "description": "Trading rationale"},
                    },
                    "required": ["symbol", "qty"],
                },
            },
            {
                "name": "place_sell_order",
                "description": "Place a market sell order for an existing position.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "symbol": {"type": "string"},
                        "qty": {"type": "number", "description": "Number of shares to sell"},
                        "reason": {"type": "string", "description": "Exit rationale"},
                    },
                    "required": ["symbol", "qty"],
                },
            },
        ]

    # ── Prompt helpers ────────────────────────────────────────────────────────

    def _build_initial_prompt(self, state: dict, learning: dict, market: dict) -> str:
        perf = learning.get("strategy_performance", {}).get(self.name, {})
        adj = learning.get("parameter_adjustments", {}).get(self.name, {})

        return f"""
You are the {self.name.replace('_', ' ').title()} strategy agent for an intraday trading system.

## Today's State
- Trade count so far: {state.get('trade_count', 0)} / {config.MAX_DAILY_TRADES}
- Open positions: {json.dumps(state.get('open_positions', {}), indent=2)}
- Realized P&L: ${state.get('realized_pnl', 0):.2f}

## Market Overview
{json.dumps(market, indent=2)}

## Your Historical Performance
- Wins: {perf.get('wins', 0)}, Losses: {perf.get('losses', 0)}
- Total P&L: ${perf.get('pnl', 0):.2f}
- Win rate: {perf.get('accuracy', 0)*100:.1f}%
- Adjusted parameters from learning: {json.dumps(adj, indent=2) if adj else 'none'}

## Watchlist
{', '.join(self.watchlist)}

## Instructions
1. Use the available tools to analyse market conditions and your watchlist.
2. Identify your best opportunities based on your strategy.
3. Check account balance before placing orders; respect position size limits ({config.MAX_POSITION_SIZE_PCT*100:.0f}% of portfolio per trade).
4. Do NOT trade if VIX > 35 or if trade count is at the daily limit.
5. All positions MUST be closed by end of day — only enter trades you can exit today.
6. After analysis and any order placement, output a JSON summary in this exact format:

```json
{{
  "summary": "one-line description of what you did",
  "signals": [
    {{"symbol": "X", "direction": "long/short/neutral", "conviction": 0-10, "reason": "..."}}
  ],
  "actions": [
    {{"type": "buy/sell/skip", "symbol": "X", "qty": N, "reason": "..."}}
  ],
  "market_assessment": "brief market read"
}}
```
""".strip()

    def _parse_final_decision(self, text: str) -> dict:
        """Extract JSON decision block from agent's final text response."""
        import re
        # Look for JSON code block
        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        # Try raw JSON
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                pass
        return {"summary": text[:200], "signals": [], "actions": []}
