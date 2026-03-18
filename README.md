# AgenticTrading — Multi-Agent Intraday Trading System

A production-grade, AI-powered intraday trading system using Claude Opus 4.6 as the reasoning engine for multiple specialized trading strategy agents.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        MASTER AGENT                              │
│  • Morning market assessment & capital allocation                 │
│  • Orchestrates all strategy agents every 5 minutes              │
│  • Portfolio-level risk enforcement                               │
│  • End-of-day position close (15 min before close)               │
└──────────────┬──────────────────────────────────────────────────┘
               │  coordinates
    ┌──────────┴──────────────────────────────────┐
    │                                             │
    ▼                                             ▼
┌──────────────────────────────────────────────────────────────┐
│               STRATEGY AGENTS (each powered by Claude)        │
│                                                               │
│  ┌────────────────┐  ┌──────────────────┐                    │
│  │  Momentum      │  │  Mean Reversion  │                    │
│  │  Agent         │  │  Agent           │                    │
│  │  RSI/MACD/     │  │  Bollinger/RSI   │                    │
│  │  trend follow  │  │  oversold bounce │                    │
│  └────────────────┘  └──────────────────┘                    │
│                                                               │
│  ┌────────────────┐  ┌──────────────────┐                    │
│  │  Breakout      │  │  Options         │                    │
│  │  Agent         │  │  Agent           │                    │
│  │  Range breaks  │  │  Calls/Puts +    │                    │
│  │  + volume conf │  │  vol strategies  │                    │
│  └────────────────┘  └──────────────────┘                    │
└──────────────────────────────────────────────────────────────┘
               │  end-of-day
               ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REPORTING & LEARNING AGENT                    │
│  • Analyses all trades and signals from the day                  │
│  • Identifies what worked / failed per strategy                  │
│  • Updates learning state with insights                          │
│  • Recommends parameter adjustments for tomorrow                 │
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
# Full trading day (blocks until EOD close)
python main.py

# Single test scan (no waiting)
python main.py --scan

# Single strategy test
python main.py --scan --strategy momentum

# Custom watchlist
python main.py --scan --symbols AAPL TSLA NVDA

# End-of-day report only
python main.py --report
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
