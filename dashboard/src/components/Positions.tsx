import { TrendingUp, TrendingDown, Minus } from 'lucide-react'
import { clsx } from 'clsx'
import type { Position } from '../types'

interface Props { positions: Position[] }

const STRATEGY_BADGE: Record<string, string> = {
  momentum:       'bg-blue-900/40 text-blue-300',
  mean_reversion: 'bg-purple-900/40 text-purple-300',
  breakout:       'bg-orange-900/40 text-orange-300',
  options:        'bg-pink-900/40 text-pink-300',
  eod_close:      'bg-gray-800 text-gray-400',
}

export function Positions({ positions }: Props) {
  const totalPnl = positions.reduce((s, p) => s + (p.unrealized_pl ?? 0), 0)

  return (
    <div className="bg-panel border border-border rounded-lg flex flex-col">
      <div className="px-4 py-3 border-b border-border flex items-center gap-2">
        <TrendingUp size={16} className="text-accent" />
        <h2 className="text-sm font-semibold text-white">Open Positions</h2>
        <span className="ml-auto text-xs text-gray-500">{positions.length} open</span>
        {positions.length > 0 && (
          <span className={clsx('text-xs font-semibold ml-2', totalPnl >= 0 ? 'text-green-400' : 'text-red-400')}>
            {totalPnl >= 0 ? '+' : ''}{totalPnl.toFixed(2)}
          </span>
        )}
      </div>

      {positions.length === 0 ? (
        <p className="text-gray-600 text-xs text-center py-8">No open positions</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="text-gray-500 border-b border-border">
                <th className="text-left px-4 py-2">Symbol</th>
                <th className="text-right px-3 py-2">Qty</th>
                <th className="text-right px-3 py-2">Avg Entry</th>
                <th className="text-right px-3 py-2">Last</th>
                <th className="text-right px-3 py-2">Unreal P&L</th>
                <th className="text-right px-3 py-2">%</th>
                <th className="text-left px-3 py-2">Strategy</th>
              </tr>
            </thead>
            <tbody>
              {positions.map((p) => {
                const entry = p.avg_entry_price ?? p.avg_price ?? 0
                const pnl   = p.unrealized_pl ?? 0
                const pct   = p.unrealized_plpc ?? 0
                const Icon  = pnl > 0 ? TrendingUp : pnl < 0 ? TrendingDown : Minus
                return (
                  <tr key={p.symbol} className="border-b border-border/50 hover:bg-surface/50">
                    <td className="px-4 py-2.5 font-semibold text-white">{p.symbol}</td>
                    <td className="px-3 py-2.5 text-right text-gray-300">{p.qty}</td>
                    <td className="px-3 py-2.5 text-right text-gray-300">${entry.toFixed(2)}</td>
                    <td className="px-3 py-2.5 text-right text-gray-200">${(p.current_price ?? 0).toFixed(2)}</td>
                    <td className={clsx('px-3 py-2.5 text-right font-semibold', pnl >= 0 ? 'text-green-400' : 'text-red-400')}>
                      <span className="flex items-center justify-end gap-1">
                        <Icon size={10} />
                        {pnl >= 0 ? '+' : ''}{pnl.toFixed(2)}
                      </span>
                    </td>
                    <td className={clsx('px-3 py-2.5 text-right', pct >= 0 ? 'text-green-400' : 'text-red-400')}>
                      {(pct * 100).toFixed(2)}%
                    </td>
                    <td className="px-3 py-2.5">
                      <span className={clsx('px-1.5 py-0.5 rounded text-[10px]', STRATEGY_BADGE[p.strategy ?? ''] ?? 'bg-gray-800 text-gray-400')}>
                        {p.strategy ?? '—'}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
