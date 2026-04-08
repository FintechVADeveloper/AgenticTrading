export interface WsEvent {
  type: string
  agent: string
  timestamp: string
  data: Record<string, unknown>
}

export interface Position {
  symbol: string
  qty: number
  avg_entry_price?: number
  avg_price?: number
  current_price: number
  market_value?: number
  unrealized_pl?: number
  unrealized_plpc?: number
  side?: string
  strategy?: string
}

export interface Trade {
  symbol: string
  side: 'buy' | 'sell'
  qty: number
  type: string
  strategy: string
  reason: string
  submitted_at: string
  filled_avg_price?: number
  order_id?: string
  status?: string
  simulation?: boolean
}

export interface Account {
  cash: number
  portfolio_value: number
  buying_power: number
  equity?: number
  simulation?: boolean
}

export interface AgentInfo {
  name: string
  description: string
  allocation: number
  signal_count: number
  latest_signal: AgentSignal | null
  enabled?: boolean
  daily_notional_limit?: number
  daily_profit_target?: number
  daily_loss_limit?: number
  today_notional?: number
  today_pnl?: number
  stopped?: boolean
  stop_reason?: string
}

export interface AgentSignal {
  summary?: string
  signals?: { symbol: string; direction: string; conviction: number; reason: string }[]
  actions?: { type: string; symbol: string; qty?: number; reason: string }[]
  market_assessment?: string
  timestamp?: string
}

export interface MarketConditions {
  vix?: number
  spy_price?: number
  spy_sma20?: number
  spy_above_sma20?: boolean
  spy_5d_momentum?: number
  market_trend?: string
  volatility_regime?: string
  recommended_risk_multiplier?: number
  timestamp?: string
}

export interface LearningState {
  strategy_performance: Record<string, StrategyPerf>
  best_setups: BestSetup[]
  market_regimes: MarketRegime[]
  parameter_adjustments: Record<string, Record<string, unknown>>
  last_updated?: string
  daily_reports: DailyReport[]
}

export interface StrategyPerf {
  wins: number
  losses: number
  pnl: number
  days: number
  accuracy: number
}

export interface BestSetup {
  description: string
  strategy: string
  market_condition: string
  date: string
}

export interface MarketRegime {
  date: string
  regime: string
  vix?: number
  spy_trend?: string
}

export interface DailyReport {
  date: string
  summary: string
  total_pnl: number
  win_rate: number
  trade_count: number
  market_regime: string
  top_insights: string[]
}

export interface ActivityEvent {
  id: string
  type: WsEvent['type']
  agent: string
  timestamp: string
  message: string
  data?: Record<string, unknown>
}

export interface AgentControl {
  enabled: boolean
  daily_notional_limit: number
  daily_profit_target: number
  daily_loss_limit: number
  runtime?: { stopped: boolean; reason: string }
  today_notional?: number
  today_pnl?: number
}

export interface ControlSettings {
  global_enabled: boolean
  agents: Record<string, AgentControl>
  updated_at?: string
}

export interface PnLSummary {
  daily_realized_pnl: number
  daily_unrealized_pnl: number
  daily_total_pnl: number
  cumulative_realized_pnl: number
  by_agent: Record<string, {
    pnl: number
    notional: number
    runtime?: { stopped: boolean; reason: string }
  }>
}
