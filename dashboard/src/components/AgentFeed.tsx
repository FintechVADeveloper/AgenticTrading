import { useEffect, useRef } from 'react'
import { Bot, Zap, TrendingUp, AlertCircle, CheckCircle2, Activity } from 'lucide-react'
import { clsx } from 'clsx'
import type { ActivityEvent } from '../types'

interface Props {
  events: ActivityEvent[]
}

const AGENT_COLORS: Record<string, string> = {
  momentum:      'text-blue-400  border-blue-700',
  mean_reversion:'text-purple-400 border-purple-700',
  breakout:      'text-orange-400 border-orange-700',
  options:       'text-pink-400  border-pink-700',
  master_agent:  'text-accent     border-indigo-700',
  system:        'text-gray-400   border-gray-700',
}

const EVENT_ICONS: Record<string, typeof Bot> = {
  agent_started:   Activity,
  agent_finished:  CheckCircle2,
  agent_decision:  TrendingUp,
  tool_call:       Zap,
  trade_executed:  AlertCircle,
  state_snapshot:  Bot,
}

function eventLabel(ev: ActivityEvent): string {
  switch (ev.type) {
    case 'agent_started':  return `${ev.agent} started`
    case 'agent_finished': return `${ev.agent} finished — ${(ev.data?.summary as string) ?? ''}`
    case 'agent_decision': return `Decision: ${(ev.data?.summary as string) ?? JSON.stringify(ev.data).slice(0, 80)}`
    case 'tool_call': {
      const tool = ev.data?.tool as string ?? ''
      const inp  = ev.data?.input as Record<string, unknown> ?? {}
      const sym  = (inp.symbol as string) ?? ''
      return `→ ${tool}${sym ? `(${sym})` : ''}`
    }
    case 'trade_executed': {
      const d = ev.data as Record<string, unknown>
      return `TRADE ${String(d.side ?? '').toUpperCase()} ${d.symbol} qty=${d.qty} @ $${d.filled_avg_price ?? '—'}`
    }
    default: return ev.message ?? ev.type
  }
}

export function AgentFeed({ events }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [events])

  return (
    <div className="bg-panel border border-border rounded-lg flex flex-col h-full">
      <div className="px-4 py-3 border-b border-border flex items-center gap-2">
        <Bot size={16} className="text-accent" />
        <h2 className="text-sm font-semibold text-white">Agent Activity</h2>
        <span className="ml-auto text-xs text-gray-600">{events.length} events</span>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-1 min-h-0">
        {events.length === 0 && (
          <p className="text-gray-600 text-xs text-center mt-8">Waiting for agent activity…</p>
        )}
        {events.map((ev) => {
          const Icon = EVENT_ICONS[ev.type] ?? Bot
          const colorClass = AGENT_COLORS[ev.agent] ?? 'text-gray-400 border-gray-700'
          const isTrade = ev.type === 'trade_executed'

          return (
            <div
              key={ev.id}
              className={clsx(
                'flex items-start gap-2 px-3 py-2 rounded text-xs border-l-2',
                colorClass.split(' ')[1],
                isTrade ? 'bg-yellow-900/10' : 'bg-surface/60',
              )}
            >
              <Icon size={12} className={clsx('mt-0.5 shrink-0', colorClass.split(' ')[0])} />
              <div className="flex-1 min-w-0">
                <div className="flex items-baseline gap-2">
                  <span className={clsx('font-semibold shrink-0', colorClass.split(' ')[0])}>
                    {ev.agent}
                  </span>
                  <span className="text-gray-300 truncate">{eventLabel(ev)}</span>
                </div>
                {isTrade && ev.data?.reason != null && (
                  <p className="text-gray-500 mt-0.5 truncate">{String(ev.data.reason)}</p>
                )}
              </div>
              <span className="text-gray-600 text-[10px] shrink-0">
                {new Date(ev.timestamp).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
              </span>
            </div>
          )
        })}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
