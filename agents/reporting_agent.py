"""Reporting & Self-Learning Agent.

This agent runs at end-of-day to:
1. Compile all trades and signals from the day into a performance report
2. Analyse what worked and what didn't across all strategies
3. Update the learning state with insights and parameter recommendations
4. Prepare adjusted strategy parameters for the next trading day
"""

import json
from datetime import datetime, date
from pathlib import Path

import anthropic

import config
from market.data_provider import get_market_conditions
from utils.logger import get_logger
from utils.state_manager import (
    get_today_trades,
    get_daily_state,
    get_learning_state,
    update_learning_state,
    append_daily_report,
)

logger = get_logger("reporting_agent")


class ReportingAgent:
    """Analyses daily trading performance and updates strategy learning state."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
        self._tools = self._build_tools()

    # ── Public API ────────────────────────────────────────────────────────────

    def run_end_of_day(self) -> dict:
        """Full EOD analysis: compile report, extract insights, update learning."""
        logger.info("=" * 60)
        logger.info("REPORTING AGENT — End-of-Day Analysis")
        logger.info("=" * 60)

        # Gather raw data
        trades = get_today_trades()
        daily_state = get_daily_state()
        market = get_market_conditions()
        learning = get_learning_state()

        # Run LLM analysis
        analysis = self._analyse_performance(trades, daily_state, market, learning)

        # Update persistent learning state
        self._update_learning_state(analysis, trades, daily_state, market)

        # Save human-readable report
        report_path = self._save_report(analysis, trades, daily_state)
        logger.info("Daily report saved to %s", report_path)

        logger.info("Reporting agent complete. Insights: %d", len(analysis.get("insights", [])))
        return analysis

    # ── LLM-powered analysis ──────────────────────────────────────────────────

    def _analyse_performance(
        self,
        trades: list[dict],
        daily_state: dict,
        market: dict,
        learning: dict,
    ) -> dict:
        """Use Claude to analyse today's performance and extract learnable insights."""

        # Compute basic trade metrics
        wins = [t for t in trades if self._trade_pnl(t) > 0]
        losses = [t for t in trades if self._trade_pnl(t) < 0]
        total_pnl = sum(self._trade_pnl(t) for t in trades)

        prompt = f"""
You are the reporting and self-learning agent for a multi-strategy intraday trading system.
Your job is to analyse today's trading performance and extract actionable insights that will
improve future performance.

## Today's Date
{date.today().isoformat()}

## Market Conditions Today
{json.dumps(market, indent=2)}

## Today's Trades ({len(trades)} total)
{json.dumps(trades, indent=2)}

## Daily Summary
- Total trades: {len(trades)}
- Winning trades: {len(wins)}
- Losing trades: {len(losses)}
- Win rate: {len(wins)/len(trades)*100:.1f}% if trades else N/A
- Total P&L: ${total_pnl:.2f}
- Realized P&L (from state): ${daily_state.get('realized_pnl', 0):.2f}

## Strategy Signals Generated
{json.dumps(daily_state.get('agent_signals', {}), indent=2)}

## Historical Performance (for comparison)
{json.dumps(learning.get('strategy_performance', {}), indent=2)}

## Previous Best Setups
{json.dumps(learning.get('best_setups', [])[-5:], indent=2)}

## Analysis Tasks
1. **Performance Attribution**: Which strategies performed well / poorly today? Why?
2. **Market Regime Analysis**: How did the market regime affect each strategy?
3. **Pattern Recognition**: What setups worked? What setups failed?
4. **Risk Assessment**: Were there any risk management issues?
5. **Parameter Recommendations**: Should any strategy parameters be adjusted?
6. **Tomorrow's Outlook**: Based on today's market conditions and performance, what should the
   strategies focus on tomorrow?

Provide a comprehensive analysis and output a JSON response with this structure:

```json
{{
  "date": "{date.today().isoformat()}",
  "summary": "one-paragraph executive summary",
  "total_pnl": {total_pnl},
  "win_rate": {len(wins)/max(len(trades),1)},
  "strategy_performance": {{
    "momentum": {{"result": "good/neutral/poor", "pnl": 0, "insights": []}},
    "mean_reversion": {{"result": "good/neutral/poor", "pnl": 0, "insights": []}},
    "breakout": {{"result": "good/neutral/poor", "pnl": 0, "insights": []}},
    "options": {{"result": "good/neutral/poor", "pnl": 0, "insights": []}}
  }},
  "insights": [
    "insight 1",
    "insight 2"
  ],
  "best_setups_today": [
    {{"description": "...", "strategy": "...", "market_condition": "..."}}
  ],
  "parameter_adjustments": {{
    "momentum": {{}},
    "mean_reversion": {{}},
    "breakout": {{}},
    "options": {{}}
  }},
  "risk_observations": [],
  "tomorrow_focus": "...",
  "market_regime_today": "..."
}}
```
"""
        try:
            response = self.client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=8096,
                thinking={"type": "adaptive"},
                messages=[{"role": "user", "content": prompt}],
            )
            text = next((b.text for b in response.content if b.type == "text"), "{}")
            import re
            match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
        except Exception as exc:
            logger.error("Performance analysis LLM call failed: %s", exc)

        # Fallback minimal analysis
        return {
            "date": date.today().isoformat(),
            "summary": f"Day completed. {len(trades)} trades, P&L: ${total_pnl:.2f}",
            "total_pnl": total_pnl,
            "win_rate": len(wins) / max(len(trades), 1),
            "insights": ["Analysis unavailable — LLM error"],
            "parameter_adjustments": {},
        }

    # ── Learning state update ──────────────────────────────────────────────────

    def _update_learning_state(
        self,
        analysis: dict,
        trades: list[dict],
        daily_state: dict,
        market: dict,
    ) -> None:
        """Update persistent learning state with today's insights."""
        learning = get_learning_state()

        # Update per-strategy performance
        strategy_perf = learning.get("strategy_performance", {})
        for strat, strat_data in analysis.get("strategy_performance", {}).items():
            existing = strategy_perf.get(strat, {"wins": 0, "losses": 0, "pnl": 0.0, "days": 0})
            strat_pnl = float(strat_data.get("pnl", 0))
            existing["pnl"] = existing.get("pnl", 0) + strat_pnl
            existing["days"] = existing.get("days", 0) + 1
            if strat_pnl > 0:
                existing["wins"] = existing.get("wins", 0) + 1
            elif strat_pnl < 0:
                existing["losses"] = existing.get("losses", 0) + 1
            total = existing["wins"] + existing["losses"]
            existing["accuracy"] = existing["wins"] / total if total else 0
            strategy_perf[strat] = existing

        # Append best setups
        best_setups = learning.get("best_setups", [])
        for setup in analysis.get("best_setups_today", []):
            setup["date"] = date.today().isoformat()
            best_setups.append(setup)
        # Keep top 50 setups
        best_setups = best_setups[-50:]

        # Append market regime
        regimes = learning.get("market_regimes", [])
        regimes.append({
            "date": date.today().isoformat(),
            "regime": analysis.get("market_regime_today", "unknown"),
            "vix": market.get("vix"),
            "spy_trend": market.get("market_trend"),
        })
        regimes = regimes[-90:]  # Keep 90 days

        # Merge parameter adjustments (new overrides old for same key)
        param_adj = learning.get("parameter_adjustments", {})
        for strat, adj in analysis.get("parameter_adjustments", {}).items():
            if adj:
                param_adj.setdefault(strat, {}).update(adj)

        updates = {
            "strategy_performance": strategy_perf,
            "best_setups": best_setups,
            "market_regimes": regimes,
            "parameter_adjustments": param_adj,
        }
        update_learning_state(updates)

        # Append to daily report history
        append_daily_report({
            "summary": analysis.get("summary", ""),
            "total_pnl": analysis.get("total_pnl", 0),
            "win_rate": analysis.get("win_rate", 0),
            "trade_count": len(trades),
            "market_regime": analysis.get("market_regime_today", ""),
            "top_insights": analysis.get("insights", [])[:3],
        })

        logger.info("Learning state updated successfully")

    # ── Report persistence ─────────────────────────────────────────────────────

    def _save_report(self, analysis: dict, trades: list[dict], daily_state: dict) -> Path:
        """Write a human-readable daily report to the reports directory."""
        from config import REPORTS_DIR
        report_path = REPORTS_DIR / f"report_{date.today().isoformat()}.json"
        full_report = {
            "analysis": analysis,
            "trades": trades,
            "daily_state": daily_state,
            "generated_at": datetime.now().isoformat(),
        }
        report_path.write_text(json.dumps(full_report, indent=2, default=str))
        return report_path

    # ── Tool definitions (for future expansion) ───────────────────────────────

    def _build_tools(self) -> list[dict]:
        return []

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _trade_pnl(trade: dict) -> float:
        """Estimate P&L for a trade record (approximate)."""
        if trade.get("side") == "sell":
            avg_price = float(trade.get("filled_avg_price", 0))
            qty = float(trade.get("qty", 0))
            # We don't have cost basis here — return 0 for now
            # Real implementation would match buys to sells
            return 0.0
        return 0.0
