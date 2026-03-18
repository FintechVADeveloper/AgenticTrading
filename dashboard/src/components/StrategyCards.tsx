import { clsx } from 'clsx'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import type { AgentInfo, LearningState } from '../types'

interface Props {
  agents: AgentInfo[]
  learning: LearningState | null
}

const AGENT_STYLE: Record<string, { border: string; badge: string; dot: string }> = {
  momentum:       { border: 'border-blue-700/50',   badge: 'bg-blue-900/30 text-blue-300',   dot: 'bg-blue-400' },
  mean_reversion: { border: 'border-purple-700/50', badge: 'bg-purple-900/30 text-purple-300', dot: 'bg-purple-400' },
  breakout:       { border: 'border-orange-700/50', badge: 'bg-orange-900/30 text-orange-300', dot: 'bg-orange-400' },
  options:        { border: 'border-pink-700/50',   badge: 'bg-pink-900/30 text-pink-300',   dot: 'bg-pink-400' },
}

export function StrategyCards({ agents, learning }: Props) {
  return (
    <div className="grid grid-cols-2 xl:grid-cols-4 gap-3">
      {agents.map((agent) => {
        const perf = learning?.strategy_performance?.[agent.name]
        const pnl  = perf?.pnl ?? 0
        const acc  = perf?.accuracy ?? 0
        const style = AGENT_STYLE[agent.name] ?? { border: 'border-gray-700', badge: 'bg-gray-800 text-gray-300', dot: 'bg-gray-400' }
        const latest = agent.latest_signal

        const pnlIcon = pnl > 0 ? TrendingUp : pnl < 0 ? TrendingDown : Minus
        const PnlIcon = pnlIcon

        return (
          <div key={agent.name} className={clsx('bg-panel border rounded-lg p-4 flex flex-col gap-3', style.border)}>
            {/* Header */}
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className={clsx('w-2 h-2 rounded-full', style.dot)} />
                  <span className="text-sm font-semibold text-white capitalize">
                    {agent.name.replace('_', ' ')}
                  </span>
                </div>
                <p className="text-[10px] text-gray-500 mt-0.5">{agent.description}</p>
              </div>
              <span className={clsx('text-[10px] px-1.5 py-0.5 rounded shrink-0', style.badge)}>
                {(agent.allocation * 100).toFixed(0)}% alloc
              </span>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-3 gap-2 text-xs">
              <Stat label="Win Rate" value={`${(acc * 100).toFixed(0)}%`} />
              <Stat label="Wins" value={String(perf?.wins ?? 0)} />
              <Stat label="Losses" value={String(perf?.losses ?? 0)} />
            </div>

            {/* P&L */}
            <div className={clsx('flex items-center gap-1 text-sm font-bold', pnl >= 0 ? 'text-green-400' : 'text-red-400')}>
              <PnlIcon size={14} />
              {pnl >= 0 ? '+' : ''}{pnl.toFixed(2)}
              <span className="text-gray-600 text-[10px] font-normal ml-auto">{perf?.days ?? 0}d</span>
            </div>

            {/* Latest signal */}
            {latest?.summary && (
              <p className="text-[10px] text-gray-500 border-t border-border pt-2 truncate">
                {latest.summary}
              </p>
            )}

            {/* Signal count */}
            <div className="text-[10px] text-gray-600">
              {agent.signal_count} signal{agent.signal_count !== 1 ? 's' : ''} today
            </div>
          </div>
        )
      })}
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-surface/60 rounded p-1.5">
      <p className="text-[10px] text-gray-600">{label}</p>
      <p className="text-xs font-semibold text-gray-200">{value}</p>
    </div>
  )
}
