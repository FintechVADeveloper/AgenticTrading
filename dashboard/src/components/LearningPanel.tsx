import { Brain, Lightbulb, BarChart2 } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import type { LearningState } from '../types'

interface Props { learning: LearningState | null }

export function LearningPanel({ learning }: Props) {
  if (!learning) return (
    <div className="bg-panel border border-border rounded-lg p-4">
      <p className="text-gray-600 text-xs">Loading learning state…</p>
    </div>
  )

  const reports = learning.daily_reports?.slice(-14) ?? []
  const insights = learning.best_setups?.slice(-5) ?? []
  const perfData = Object.entries(learning.strategy_performance ?? {}).map(([name, p]) => ({
    name: name.replace('_', ' '),
    pnl: +(p.pnl ?? 0).toFixed(2),
    accuracy: +((p.accuracy ?? 0) * 100).toFixed(0),
  }))

  return (
    <div className="bg-panel border border-border rounded-lg flex flex-col">
      <div className="px-4 py-3 border-b border-border flex items-center gap-2">
        <Brain size={16} className="text-accent" />
        <h2 className="text-sm font-semibold text-white">Learning &amp; Insights</h2>
        {learning.last_updated && (
          <span className="ml-auto text-[10px] text-gray-600">
            Updated {new Date(learning.last_updated).toLocaleDateString()}
          </span>
        )}
      </div>

      <div className="p-4 grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Strategy P&L bar chart */}
        <div>
          <div className="flex items-center gap-1 mb-2">
            <BarChart2 size={12} className="text-gray-500" />
            <p className="text-xs text-gray-400">Cumulative P&L by Strategy</p>
          </div>
          <ResponsiveContainer width="100%" height={120}>
            <BarChart data={perfData} margin={{ top: 0, right: 0, left: -20, bottom: 0 }}>
              <XAxis dataKey="name" tick={{ fontSize: 9, fill: '#6b7280' }} tickLine={false} axisLine={false} />
              <YAxis tick={{ fontSize: 9, fill: '#6b7280' }} tickLine={false} axisLine={false} tickFormatter={v => `$${v}`} />
              <Tooltip
                contentStyle={{ background: '#1a1d27', border: '1px solid #2a2d3a', borderRadius: 6, fontSize: 11 }}
                formatter={(v: number) => [`$${v}`, 'P&L']}
              />
              {perfData.map((_entry, i) => (
                <Bar key={i} dataKey="pnl" radius={[3, 3, 0, 0]}>
                  {perfData.map((e, idx) => (
                    <Cell key={idx} fill={e.pnl >= 0 ? '#22c55e' : '#ef4444'} />
                  ))}
                </Bar>
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Best setups */}
        <div>
          <div className="flex items-center gap-1 mb-2">
            <Lightbulb size={12} className="text-yellow-500" />
            <p className="text-xs text-gray-400">Recent Best Setups</p>
          </div>
          <div className="space-y-1.5">
            {insights.length === 0 && <p className="text-gray-600 text-xs">No setups yet</p>}
            {insights.map((s, i) => (
              <div key={i} className="bg-surface/60 rounded p-2">
                <p className="text-[10px] text-gray-300">{s.description}</p>
                <div className="flex gap-2 mt-1">
                  <span className="text-[9px] text-accent">{s.strategy}</span>
                  <span className="text-[9px] text-gray-600">{s.market_condition}</span>
                  <span className="text-[9px] text-gray-600 ml-auto">{s.date}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Daily report history */}
        <div>
          <div className="flex items-center gap-1 mb-2">
            <BarChart2 size={12} className="text-gray-500" />
            <p className="text-xs text-gray-400">Recent Daily Reports</p>
          </div>
          <div className="space-y-1 max-h-40 overflow-y-auto">
            {reports.length === 0 && <p className="text-gray-600 text-xs">No reports yet</p>}
            {[...reports].reverse().map((r, i) => (
              <div key={i} className="flex items-center justify-between text-[10px] border-b border-border/30 pb-1">
                <span className="text-gray-500">{r.date}</span>
                <span className={r.total_pnl >= 0 ? 'text-green-400' : 'text-red-400'}>
                  {r.total_pnl >= 0 ? '+' : ''}{r.total_pnl.toFixed(0)}
                </span>
                <span className="text-gray-500">{r.trade_count}t</span>
                <span className="text-gray-600">{(r.win_rate * 100).toFixed(0)}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
