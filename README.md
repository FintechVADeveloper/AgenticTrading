# AgenticTrading — Multi-Agent Intraday Trading System

A production-grade, AI-powered intraday trading system using Claude Opus 4.6 as the reasoning engine for multiple specialized trading strategy agents.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     TRADING SESSION CONTROLLER                   │
│  • Orchestrates all strategy agents every 5 minutes             │
│  • Enforces per-agent controls (on/off + daily limits)          │
│  • Applies portfolio-level risk and daily P&L stop rules        │
│  • End-of-day position close (15 min before close)              │
└──────────────┬──────────────────────────────────────────────────┘
               │  coordinates
               ▼
┌──────────────────────────────────────────────────────────────┐
│                      STRATEGY AGENTS                           │
│                                                               │
│  ┌────────────────┐  ┌──────────────────┐  ┌──────────────┐  │
│  │ Momentum       │  │ Mean Reversion   │  │ Breakout     │  │
│  │ (stocks/ETFs)  │  │ (stocks/ETFs)    │  │ (stocks/ETFs)│  │
│  └────────────────┘  └──────────────────┘  └──────────────┘  │
│                                                               │
│  ┌────────────────┐  ┌──────────────────────────────────────┐ │
│  │ Options        │  │ Prediction Markets                   │ │
│  │ (equity proxy) │  │ (weather/sports/politics; adapter)  │ │
│  └────────────────┘  └──────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                 EXECUTION + P&L LEDGER + CONTROLS               │
│  • Alpaca equity execution                                       │
│  • Prediction market adapter (simulation-first)                  │
│  • Daily/cumulative P&L rollup                                   │
│  • Risk stop events published to dashboard                       │
└─────────────────────────────────────────────────────────────────┘
```

## Strategies

| Agent | Style | Key Indicators | Typical Trades/Day |
|-------|-------|---------------|-------------------|
| **Momentum** | Trend-following | RSI, MACD, SMA, Volume | 2-4 |
| **Mean Reversion** | Counter-trend | Bollinger Bands, RSI extremes, ATR | 1-3 |
| **Breakout** | Range expansion | 52-wk high/low, volume ratio | 1-2 |
| **Options** | Leveraged directional | IV, options chain, spreads | 1-2 |

## Asset Classes

- **Stocks** — Large-cap S&P 500 components (AAPL, MSFT, NVDA, etc.)
- **ETFs** — SPY, QQQ, IWM, sector ETFs
- **Options** — Near-term calls/puts on high-liquidity names

## Risk Management

- Max position size: 5% of portfolio per trade
- Max total exposure: 80% of portfolio
- Max daily trades: 50
- All positions closed 15 minutes before market close (4:00 PM ET)
- No trading when VIX > 35
- Trade count limit enforced across all agents

## Dashboard

A real-time React + FastAPI dashboard lets you watch the agents think and trade live.

```
┌─────────────────────────────────────────────────────────────────┐
│  Header — Portfolio value · Cash · VIX · Trend · WS status       │
├─────────────────────────────────────────────────────────────────┤
│  Strategy Cards (4) — Win rate · P&L · Allocation · Signals      │
├────────────────────┬────────────────────────────────────────────┤
│  Agent Activity    │  Open Positions table                       │
│  Feed (live WS)    ├────────────────────────────────────────────┤
│                    │  Intraday P&L Chart                         │
├────────────────────┴────────────────────────────────────────────┤
│  Trade Log (all today's trades, live)                            │
├─────────────────────────────────────────────────────────────────┤
│  Learning & Insights — Setups · Strategy P&L bars · Reports      │
└─────────────────────────────────────────────────────────────────┘
```

### Start the dashboard

```bash
# First run — installs Node deps and builds React, then starts FastAPI
./start_dashboard.sh --build

# Subsequent runs (skip rebuild)
./start_dashboard.sh

# Open in browser
open http://localhost:8000
```

The trading system (`main.py`) and the dashboard (`start_dashboard.sh`) run independently.
Start the dashboard first, then start the trading system — the Agent Activity feed will
populate in real-time as agents analyze the market and place trades.

### New control features

- Turn each strategy agent on/off from the dashboard.
- Set per-agent daily notional trade cap.
- Set per-agent daily stop profit and stop loss.
- View portfolio-level daily and cumulative P&L in the header.
- Monitor risk-stop events in the agent activity feed.

### Control + P&L API

- `GET /api/control/settings` — current global + per-agent controls
- `PUT /api/control/settings` — update controls
- `POST /api/control/agents/{agent_name}/toggle` — toggle a specific agent
- `GET /api/pnl/summary` — daily and cumulative P&L summary
- `GET /api/pnl/by-agent` — per-agent daily and cumulative P&L

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your Alpaca paper trading keys and Anthropic API key
```

Get Alpaca paper trading keys at [alpaca.markets](https://alpaca.markets) (free).

### 3. Run

```bash
# Terminal 1 — start dashboard
./start_dashboard.sh --build

# Terminal 2 — run trading system
python main.py --scan    # single test scan
python main.py           # full trading day
python main.py --report  # EOD report only
```

## Project Structure

```
AgenticTrading/
├── main.py                         # Entry point
├── config.py                       # Configuration & env vars
├── requirements.txt
├── .env.example
│
├── agents/
│   ├── master_agent.py             # Master orchestrator
│   ├── reporting_agent.py          # Reporting & self-learning
│   └── strategies/
│       ├── base_strategy.py        # Base agent class (agentic loop)
│       ├── momentum_agent.py
│       ├── mean_reversion_agent.py
│       ├── breakout_agent.py
│       └── options_agent.py
│
├── market/
│   ├── data_provider.py            # Market data (yfinance)
│   └── broker.py                   # Order execution (Alpaca)
│
├── utils/
│   ├── logger.py                   # Centralized logging
│   └── state_manager.py            # Shared JSON state
│
└── data/
    ├── trades/                     # Daily trade logs (JSON)
    ├── reports/                    # Daily analysis reports + logs
    └── learning/                   # Persistent learning state
```

## Self-Learning Loop

Each evening, the Reporting Agent:
1. Reviews all trades and signals
2. Attributes P&L to each strategy
3. Identifies profitable patterns as "best setups"
4. Recommends parameter adjustments (e.g., raise RSI threshold, change position sizing)
5. Updates the learning state JSON

The next day, the Master Agent and each Strategy Agent read these insights to adapt their behavior.

## Paper Trading (Default)

The system defaults to **Alpaca paper trading** — no real money is at risk. The broker module has a built-in simulation fallback if no Alpaca keys are provided.

> **Warning**: To trade with real money, change `ALPACA_BASE_URL` to `https://api.alpaca.markets`. Only do this after thorough paper trading validation.
