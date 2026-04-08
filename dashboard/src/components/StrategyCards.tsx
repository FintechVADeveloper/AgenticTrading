import { clsx } from 'clsx'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { AgentInfo, AgentControl, LearningState } from '../types'

interface Props {
  agents: AgentInfo[]
  learning: LearningState | null
  controls: Record<string, AgentControl>
  onToggleAgent: (agent: string, enabled: boolean) => Promise<void>
  onSaveControls: (agent: string, next: Partial<AgentControl>) => Promise<void>
}

const AGENT_STYLE: Record<string, { border: string; badge: string; dot: string }> = {
  momentum:       { border: 'border-blue-700/50',   badge: 'bg-blue-900/30 text-blue-300',   dot: 'bg-blue-400' },
  prediction:     { border: 'border-purple-700/50', badge: 'bg-purple-900/30 text-purple-300', dot: 'bg-purple-400' },
}

type DraftMap = Record<string, { daily_notional_limit: string; daily_profit_target: string; daily_loss_limit: string }>

export function StrategyCards({ agents, learning, controls, onToggleAgent, onSaveControls }: Props) {
  const [drafts, setDrafts] = useState<DraftMap>({})

  useEffect(() => {
    const next: DraftMap = {}
    for (const a of agents) {
      const c = controls[a.name]
      next[a.name] = {
        daily_notional_limit: String(c?.daily_notional_limit ?? a.daily_notional_limit ?? 0),
        daily_profit_target: String(c?.daily_profit_target ?? a.daily_profit_target ?? 0),
        daily_loss_limit: String(c?.daily_loss_limit ?? a.daily_loss_limit ?? 0),
      }
    }
    setDrafts(next)
  }, [agents, controls])

  return (
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-3">
      {agents.map((agent) => {
        const perf = learning?.strategy_performance?.[agent.name]
        const pnl  = perf?.pnl ?? 0
        const acc  = perf?.accuracy ?? 0
        const style = AGENT_STYLE[agent.name] ?? { border: 'border-gray-700', badge: 'bg-gray-800 text-gray-300', dot: 'bg-gray-400' }
        const latest = agent.latest_signal
        const ctrl = controls[agent.name]
        const isEnabled = ctrl?.enabled ?? agent.enabled ?? true
        const isStopped = ctrl?.runtime?.stopped ?? agent.stopped ?? false
        const stopReason = ctrl?.runtime?.reason || agent.stop_reason
        const draft = drafts[agent.name] ?? { daily_notional_limit: '0', daily_profit_target: '0', daily_loss_limit: '0' }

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
              <div className="flex items-center gap-2">
                <span className={clsx('text-[10px] px-1.5 py-0.5 rounded shrink-0', style.badge)}>
                  {(agent.allocation * 100).toFixed(0)}% alloc
                </span>
                <button
                  onClick={() => onToggleAgent(agent.name, !isEnabled)}
                  className={clsx(
                    'text-[10px] px-2 py-1 rounded border',
                    isEnabled ? 'bg-green-900/30 text-green-300 border-green-700/40' : 'bg-gray-800 text-gray-300 border-gray-700',
                  )}
                >
                  {isEnabled ? 'ON' : 'OFF'}
                </button>
              </div>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-3 gap-2 text-xs">
              <Stat label="Win Rate" value={`${(acc * 100).toFixed(0)}%`} />
              <Stat label="Wins" value={String(perf?.wins ?? 0)} />
              <Stat label="Losses" value={String(perf?.losses ?? 0)} />
            </div>

            {/* P&L */}
            <div className={clsx('flex items-center gap-1 text-sm font-bold', (agent.today_pnl ?? pnl) >= 0 ? 'text-green-400' : 'text-red-400')}>
              <PnlIcon size={14} />
              {(agent.today_pnl ?? pnl) >= 0 ? '+' : ''}{(agent.today_pnl ?? pnl).toFixed(2)}
              <span className="text-gray-600 text-[10px] font-normal ml-auto">{perf?.days ?? 0}d</span>
            </div>

            {/* Latest signal */}
            {latest?.summary && (
              <p className="text-[10px] text-gray-500 border-t border-border pt-2 truncate">
                {latest.summary}
              </p>
            )}

            {isStopped && (
              <p className="text-[10px] text-red-400 bg-red-950/20 border border-red-900/40 rounded px-2 py-1">
                Stopped for day: {stopReason || 'Risk threshold reached'}
              </p>
            )}

            <div className="grid grid-cols-3 gap-2">
              <LabeledInput
                label="Daily trade $"
                value={draft.daily_notional_limit}
                onChange={(v) => setDrafts(prev => ({ ...prev, [agent.name]: { ...draft, daily_notional_limit: v } }))}
              />
              <LabeledInput
                label="Profit stop $"
                value={draft.daily_profit_target}
                onChange={(v) => setDrafts(prev => ({ ...prev, [agent.name]: { ...draft, daily_profit_target: v } }))}
              />
              <LabeledInput
                label="Loss stop $"
                value={draft.daily_loss_limit}
                onChange={(v) => setDrafts(prev => ({ ...prev, [agent.name]: { ...draft, daily_loss_limit: v } }))}
              />
            </div>
            <button
              className="text-[11px] px-2 py-1 rounded bg-accent/80 hover:bg-accent text-black font-medium"
              onClick={() =>
                onSaveControls(agent.name, {
                  daily_notional_limit: Number(draft.daily_notional_limit || 0),
                  daily_profit_target: Number(draft.daily_profit_target || 0),
                  daily_loss_limit: Number(draft.daily_loss_limit || 0),
                })
              }
            >
              Save limits
            </button>

            {/* Signal count */}
            <div className="text-[10px] text-gray-500 flex items-center justify-between">
              <span>{agent.signal_count} signal{agent.signal_count !== 1 ? 's' : ''} today</span>
              <span>Notional: ${(agent.today_notional ?? 0).toFixed(0)}</span>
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

function LabeledInput({ label, value, onChange }: { label: string; value: string; onChange: (v: string) => void }) {
  return (
    <label className="bg-surface/60 rounded p-1.5 block">
      <p className="text-[10px] text-gray-600">{label}</p>
      <input
        className="w-full bg-transparent text-xs text-gray-200 outline-none border border-border rounded px-1 py-0.5 mt-1"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        inputMode="decimal"
      />
    </label>
  )
}
