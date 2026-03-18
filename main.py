#!/usr/bin/env python3
"""
AgenticTrading — Multi-Agent Intraday Trading System
=====================================================

Entry point for the trading system. Supports multiple run modes:

  python main.py                  # Full trading day (blocks until EOD)
  python main.py --scan           # Single scan cycle (test mode)
  python main.py --report         # Run EOD report only
  python main.py --symbols AAPL MSFT NVDA  # Custom watchlist

Usage:
  Ensure .env is populated (see .env.example) before running.
"""

import argparse
import sys
from datetime import datetime

import pytz

from agents.master_agent import MasterAgent
from agents.reporting_agent import ReportingAgent
from utils.logger import get_logger

logger = get_logger("main")
ET = pytz.timezone("America/New_York")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AgenticTrading — Multi-Agent Intraday Trader")
    parser.add_argument("--scan", action="store_true", help="Run a single strategy scan and exit")
    parser.add_argument("--report", action="store_true", help="Run end-of-day reporting only")
    parser.add_argument("--symbols", nargs="+", help="Custom watchlist symbols")
    parser.add_argument("--strategy", choices=["momentum", "mean_reversion", "breakout", "options"],
                        help="Run a single strategy agent only")
    parser.add_argument("--with-api", action="store_true",
                        help="Start the dashboard API server in a background thread (same process = shared event bus)")
    parser.add_argument("--api-port", type=int, default=8000, help="Dashboard API port (default: 8000)")
    return parser.parse_args()


def start_api_server(port: int) -> None:
    """Launch FastAPI + WebSocket server in a daemon thread."""
    import uvicorn
    from api.main import app
    logger.info("Starting dashboard API on http://0.0.0.0:%d", port)
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")


def main() -> None:
    args = parse_args()
    now_et = datetime.now(ET)

    logger.info("AgenticTrading starting — %s", now_et.strftime("%Y-%m-%d %H:%M %Z"))
    logger.info("Mode: %s", "scan" if args.scan else "report" if args.report else "full_day")

    watchlist = args.symbols or None  # None uses config.DEFAULT_WATCHLIST

    # Start dashboard API in a background daemon thread so the event bus queue
    # is shared in-process — the only way real-time WS events work.
    if getattr(args, "with_api", False):
        import threading
        api_thread = threading.Thread(
            target=start_api_server,
            args=(args.api_port,),
            daemon=True,
            name="api-server",
        )
        api_thread.start()
        logger.info("Dashboard available at http://localhost:%d", args.api_port)

    if args.report:
        # EOD reporting only
        reporting_agent = ReportingAgent()
        result = reporting_agent.run_end_of_day()
        logger.info("Report complete. Summary: %s", result.get("summary", ""))
        return

    if args.scan:
        # Single scan cycle — useful for testing
        master = MasterAgent(watchlist=watchlist)
        if args.strategy:
            agent = master.strategy_agents.get(args.strategy)
            if not agent:
                logger.error("Unknown strategy: %s", args.strategy)
                sys.exit(1)
            result = agent.run()
            logger.info("Single strategy run complete: %s", result.get("summary", ""))
        else:
            result = master.run_single_scan()
            logger.info("Single scan complete")
        return

    # Full trading day
    master = MasterAgent(watchlist=watchlist)
    try:
        session_result = master.run_trading_day()
    except KeyboardInterrupt:
        logger.warning("Trading interrupted by user — attempting EOD close")
        master._end_of_day_close()
        session_result = {"interrupted": True}

    # Always run EOD report
    logger.info("Running end-of-day report")
    reporting_agent = ReportingAgent()
    report = reporting_agent.run_end_of_day()
    logger.info("EOD report complete: %s", report.get("summary", ""))


if __name__ == "__main__":
    main()
