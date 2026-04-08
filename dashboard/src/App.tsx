import { useState, useCallback, useEffect } from 'react'
import { Header } from './components/Header'
import { AgentFeed } from './components/AgentFeed'
import { Positions } from './components/Positions'
import { TradeLog } from './components/TradeLog'
import { PnLChart } from './components/PnLChart'
import { StrategyCards } from './components/StrategyCards'
import { LearningPanel } from './components/LearningPanel'
import { useWebSocket } from './hooks/useWebSocket'
import { useApi } from './hooks/useApi'
import { useControlApi } from './hooks/useControlApi'
import type {
  WsEvent, ActivityEvent,
  Account, Position, Trade,
  AgentInfo, MarketConditions, LearningState, PnLSummary,
} from './types'

const WS_URL = `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`
const MAX_EVENTS = 200

let _eventCounter = 0

export default function App() {
  // Live state updated via WebSocket
  const [events, setEvents]       = useState<ActivityEvent[]>([])
  const [positions, setPositions] = useState<Position[]>([])
  const [account, setAccount]     = useState<Account | null>(null)

  // Polled state (REST + auto-refresh)
  const { data: trades }  = useApi<Trade[]>('/api/trades', 10_000)
  const { data: agents }  = useApi<{ agents: AgentInfo[] }>('/api/agents', 15_000)
  const { data: market }  = useApi<MarketConditions>('/api/account/market', 30_000)
  const { data: learning }= useApi<LearningState>('/api/learning', 60_000)
  const { data: posData } = useApi<Position[]>('/api/account/positions', 10_000)
  const { data: pnl } = useApi<PnLSummary>('/api/pnl/summary', 10_000)
  const { settings, toggleAgent, saveAgentLimits } = useControlApi()

  // Sync REST positions when polled (WebSocket updates take priority when active)
  useEffect(() => { if (posData) setPositions(posData) }, [posData])

  const handleWsEvent = useCallback((ev: WsEvent) => {
    const id = String(++_eventCounter)

    // Update positions and account from state snapshots
    if (ev.type === 'state_snapshot') {
      const d = ev.data as any
      if (d.positions)  setPositions(d.positions)
      if (d.account)    setAccount(d.account)
      return // don't add snapshot to feed
    }

    // Add to activity feed
    const activity: ActivityEvent = {
      id,
      type: ev.type,
      agent: ev.agent,
      timestamp: ev.timestamp,
      message: '',
      data: ev.data,
    }
    setEvents(prev => [...prev.slice(-MAX_EVENTS + 1), activity])

    // Update positions live on trade execution
    if (ev.type === 'trade_executed') {
      fetch('/api/account/positions').then(r => r.json()).then(setPositions).catch(() => {})
    }
  }, [])

  const { connected } = useWebSocket(WS_URL, handleWsEvent)

  const agentList = agents?.agents ?? []

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-surface">
      <Header connected={connected} account={account} market={market} pnlSummary={pnl ?? null} />

      <main className="flex-1 overflow-y-auto p-4 space-y-4">
        {/* Strategy cards row */}
        <StrategyCards
          agents={agentList}
          learning={learning ?? null}
          controls={settings?.agents ?? {}}
          onSaveControls={saveAgentLimits}
          onToggleAgent={toggleAgent}
        />

        {/* Main content grid */}
        <div className="grid grid-cols-1 xl:grid-cols-3 gap-4" style={{ minHeight: '420px' }}>
          {/* Agent feed — tall left column */}
          <div className="xl:col-span-1 h-96 xl:h-auto">
            <AgentFeed events={events} />
          </div>

          {/* Right two-thirds: positions + chart */}
          <div className="xl:col-span-2 flex flex-col gap-4">
            <Positions positions={positions} />
            <PnLChart trades={trades ?? []} />
          </div>
        </div>

        {/* Trade log */}
        <div className="h-64">
          <TradeLog trades={trades ?? []} />
        </div>

        {/* Learning panel */}
        <LearningPanel learning={learning ?? null} />
      </main>
    </div>
  )
}
