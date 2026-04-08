"""Master Agent — orchestrates all strategy agents and manages capital allocation.

The master agent:
1. Checks market conditions and decides how to allocate capital across strategies
2. Runs each strategy agent in sequence (or parallel in future)
3. Manages overall risk and enforces portfolio-level limits
4. Triggers end-of-day position close before market close
5. Coordinates with the reporting agent for daily learning
"""

import json
import time
from datetime import datetime, timedelta
from typing import Optional

import anthropic
import pytz

import config
from agents.strategies.momentum_agent import MomentumAgent
from agents.strategies.prediction_agent import PredictionAgent
from market.broker import Broker
from market.data_provider import get_market_conditions
from utils.control_manager import get_control_state
from utils.logger import get_logger
from utils.risk_manager import can_agent_trade
from utils.state_manager import (
    get_daily_state,
    update_daily_state,
    get_learning_state,
)

logger = get_logger("master_agent")
ET = pytz.timezone("America/New_York")


class MasterAgent:
    """Orchestrates all strategy agents and manages the trading session."""

    def __init__(self, watchlist: Optional[list[str]] = None):
        self.watchlist = watchlist or config.DEFAULT_WATCHLIST
        self.broker = Broker()
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

        # Instantiate strategy agents
        self.strategy_agents = {
            "momentum": MomentumAgent(self.broker, self.watchlist),
            "prediction": PredictionAgent(self.broker, self.watchlist),
        }
        logger.info("Master agent initialised with strategies: %s", list(self.strategy_agents.keys()))

    # ── Main entry point ───────────────────────────────────────────────────────

    def run_trading_day(self) -> dict:
        """Run a full trading day: morning setup, intraday loops, EOD close."""
        logger.info("=" * 60)
        logger.info("TRADING DAY STARTED — %s", datetime.now(ET).strftime("%Y-%m-%d %H:%M %Z"))
        logger.info("=" * 60)

        session_results = {
            "date": datetime.now(ET).date().isoformat(),
            "morning_assessment": {},
            "strategy_runs": [],
            "eod_close": {},
        }

        # 1. Morning assessment — decide allocations
        morning = self._morning_assessment()
        session_results["morning_assessment"] = morning

        if not morning.get("proceed", True):
            logger.warning("Master agent decided NOT to trade today: %s", morning.get("reason"))
            return session_results

        # 2. Intraday loop: scan and act every N minutes until EOD close window
        loop_interval_seconds = 300  # scan every 5 minutes
        runs_completed = 0

        while True:
            now_et = datetime.now(ET)

            # Check if we've hit the EOD close window
            if self._should_close_positions(now_et):
                logger.info("Approaching market close — triggering EOD position close")
                eod = self._end_of_day_close()
                session_results["eod_close"] = eod
                break

            # Check if market is open
            if not self._market_is_open(now_et):
                logger.info("Market not open (ET: %s) — waiting", now_et.strftime("%H:%M"))
                time.sleep(60)
                continue

            # Run all strategy agents
            logger.info("--- Intraday scan #%d at %s ---", runs_completed + 1, now_et.strftime("%H:%M"))
            run_results = self._run_all_strategies()
            session_results["strategy_runs"].append({
                "scan": runs_completed + 1,
                "time": now_et.isoformat(),
                "results": run_results,
            })
            runs_completed += 1

            # Master-level risk check after each scan
            self._enforce_portfolio_risk()

            # Sleep until next scan
            logger.info("Next scan in %d seconds", loop_interval_seconds)
            time.sleep(loop_interval_seconds)

        logger.info("Trading day complete. Runs: %d", runs_completed)
        return session_results

    def run_single_scan(self) -> dict:
        """Run one scan cycle (useful for testing or manual triggering)."""
        logger.info("Running single strategy scan")
        return self._run_all_strategies()

    # ── Morning assessment ─────────────────────────────────────────────────────

    def _morning_assessment(self) -> dict:
        """Use Claude to decide whether and how aggressively to trade today."""
        logger.info("Running morning market assessment")
        market = get_market_conditions()
        learning = get_learning_state()
        account = self.broker.get_account()

        prompt = f"""
You are the master trading agent overseeing a multi-strategy intraday trading system.

## Market Conditions Right Now
{json.dumps(market, indent=2)}

## Account
{json.dumps(account, indent=2)}

## Historical Performance (last 30 days learning)
{json.dumps(learning.get('strategy_performance', {}), indent=2)}

## Recent Market Regimes
{json.dumps(learning.get('market_regimes', [])[-5:], indent=2)}

## Task
Assess whether conditions are suitable for trading today. Decide:
1. Should we trade? (proceed: true/false)
2. Risk level: conservative / normal / aggressive
3. Capital allocation percentages for each strategy (must sum to ≤ 100%)
4. Which strategies to activate today and why

Respond in JSON:
{{
  "proceed": true,
  "reason": "...",
  "risk_level": "normal",
  "strategy_allocations": {{
    "momentum": 0.60,
    "prediction": 0.40
  }},
  "market_notes": "..."
}}
"""
        try:
            response = self.client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=2048,
                thinking={"type": "adaptive"},
                messages=[{"role": "user", "content": prompt}],
            )
            text = next((b.text for b in response.content if b.type == "text"), "{}")
            import re
            match = re.search(r"\{.*\}", text, re.DOTALL)
            assessment = json.loads(match.group(0)) if match else {"proceed": True}
        except Exception as exc:
            logger.error("Morning assessment LLM call failed: %s", exc)
            assessment = {"proceed": True, "risk_level": "conservative"}

        # Store allocations in daily state
        update_daily_state({"agent_allocations": assessment.get("strategy_allocations", {})})
        logger.info("Morning assessment: proceed=%s, risk=%s", assessment.get("proceed"), assessment.get("risk_level"))
        return assessment

    # ── Strategy orchestration ─────────────────────────────────────────────────

    def _run_all_strategies(self) -> dict:
        """Run all strategy agents and consolidate their signals."""
        state = get_daily_state()
        account = self.broker.get_account()
        portfolio_value = account.get("portfolio_value", 0)
        controls = get_control_state()
        global_enabled = controls.get("global_enabled", True)

        results = {}
        for name, agent in self.strategy_agents.items():
            if not global_enabled:
                logger.warning("Global trading toggle disabled; skipping %s", name)
                results[name] = {"summary": "Skipped: global trading disabled", "signals": [], "actions": []}
                continue

            allowed, reason = can_agent_trade(name, order_notional=0.0)
            if not allowed:
                logger.info("Skipping %s agent: %s", name, reason)
                results[name] = {"summary": f"Skipped: {reason}", "signals": [], "actions": []}
                continue

            allocation_pct = state.get("agent_allocations", {}).get(name, 0.50)
            allocated_capital = portfolio_value * allocation_pct
            logger.info("Running %s agent (allocation: $%.0f)", name, allocated_capital)

            try:
                result = agent.run()
                results[name] = result
            except Exception as exc:
                logger.error("Strategy agent %s failed: %s", name, exc)
                results[name] = {"error": str(exc)}

        # Master consolidation — check for conflicts / over-concentration
        self._consolidate_and_arbitrate(results)
        return results

    def _consolidate_and_arbitrate(self, results: dict) -> None:
        """Resolve conflicts between strategy signals (e.g., one buys, another sells same symbol)."""
        symbol_votes: dict[str, list] = {}
        for agent_name, result in results.items():
            for signal in result.get("signals", []):
                sym = signal.get("symbol")
                if sym:
                    symbol_votes.setdefault(sym, []).append({
                        "agent": agent_name,
                        "direction": signal.get("direction"),
                        "conviction": signal.get("conviction", 0),
                    })

        # Log any conflicts
        for sym, votes in symbol_votes.items():
            directions = set(v["direction"] for v in votes)
            if len(directions) > 1:
                logger.warning(
                    "CONFLICT on %s: %s",
                    sym,
                    [(v["agent"], v["direction"]) for v in votes],
                )

    # ── Risk enforcement ───────────────────────────────────────────────────────

    def _enforce_portfolio_risk(self) -> None:
        """Check overall exposure and close positions if limits are breached."""
        positions = self.broker.get_positions()
        account = self.broker.get_account()
        portfolio_value = account.get("portfolio_value", 1)

        total_market_value = sum(abs(float(p.get("market_value", 0))) for p in positions)
        exposure_pct = total_market_value / portfolio_value if portfolio_value else 0

        if exposure_pct > config.MAX_TOTAL_EXPOSURE_PCT:
            logger.warning(
                "Total exposure %.1f%% exceeds limit %.1f%% — trimming positions",
                exposure_pct * 100,
                config.MAX_TOTAL_EXPOSURE_PCT * 100,
            )
            # Close smallest positions first until within limit
            positions_sorted = sorted(positions, key=lambda p: abs(float(p.get("market_value", 0))))
            for pos in positions_sorted:
                if exposure_pct <= config.MAX_TOTAL_EXPOSURE_PCT * 0.9:
                    break
                self.broker.place_market_order(
                    pos["symbol"],
                    abs(float(pos.get("qty", 0))),
                    "sell",
                    "risk_management",
                    "Exposure limit breach",
                )
                exposure_pct -= abs(float(pos.get("market_value", 0))) / portfolio_value

    # ── End of day ─────────────────────────────────────────────────────────────

    def _end_of_day_close(self) -> dict:
        """Close all positions before market close."""
        self.broker.cancel_all_orders()
        results = self.broker.close_all_positions()
        positions_closed = len(results)
        logger.info("EOD close complete: %d positions closed", positions_closed)
        return {
            "positions_closed": positions_closed,
            "details": results,
            "time": datetime.now(ET).isoformat(),
        }

    # ── Market timing helpers ──────────────────────────────────────────────────

    def _market_is_open(self, now_et: datetime) -> bool:
        if now_et.weekday() >= 5:  # Saturday/Sunday
            return False
        open_time = now_et.replace(hour=config.MARKET_OPEN_HOUR, minute=config.MARKET_OPEN_MINUTE, second=0)
        close_time = now_et.replace(hour=config.MARKET_CLOSE_HOUR, minute=config.MARKET_CLOSE_MINUTE, second=0)
        return open_time <= now_et < close_time

    def _should_close_positions(self, now_et: datetime) -> bool:
        close_time = now_et.replace(
            hour=config.MARKET_CLOSE_HOUR,
            minute=config.MARKET_CLOSE_MINUTE,
            second=0,
        )
        close_buffer = close_time - timedelta(minutes=config.CLOSE_POSITIONS_MINUTES_BEFORE)
        return now_et >= close_buffer
