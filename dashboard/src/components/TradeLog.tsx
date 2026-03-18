import { List } from 'lucide-react'
import { clsx } from 'clsx'
import type { Trade } from '../types'

interface Props { trades: Trade[] }

const SIDE_COLORS = {
  buy:  'bg-green-900/40 text-green-300',
  sell: 'bg-red-900/40 text-red-300',
}

const STRATEGY_COLORS: Record<string, string> = {
  momentum:       'text-blue-400',
  mean_reversion: 'text-purple-400',
  breakout:       'text-orange-400',
  options:        'text-pink-400',
  eod_close:      'text-gray-500',
  risk_management:'text-yellow-500',
}

export function TradeLog({ trades }: Props) {
  const reversed = [...trades].reverse()

  return (
    <div className="bg-panel border border-border rounded-lg flex flex-col h-full">
      <div className="px-4 py-3 border-b border-border flex items-center gap-2">
        <List size={16} className="text-accent" />
        <h2 className="text-sm font-semibold text-white">Trade Log</h2>
        <span className="ml-auto text-xs text-gray-500">{trades.length} trades today</span>
      </div>

      <div className="flex-1 overflow-y-auto min-h-0">
        {reversed.length === 0 ? (
          <p className="text-gray-600 text-xs text-center py-8">No trades yet today</p>
        ) : (
          <table className="w-full text-xs">
            <thead className="sticky top-0 bg-panel z-10">
              <tr className="text-gray-500 border-b border-border">
                <th className="text-left px-4 py-2">Time</th>
                <th className="text-left px-3 py-2">Symbol</th>
                <th className="text-left px-3 py-2">Side</th>
                <th className="text-right px-3 py-2">Qty</th>
                <th className="text-right px-3 py-2">Fill</th>
                <th className="text-left px-3 py-2">Strategy</th>
                <th className="text-left px-3 py-2 hidden lg:table-cell">Reason</th>
              </tr>
            </thead>
            <tbody>
              {reversed.map((t, i) => (
                <tr key={i} className="border-b border-border/40 hover:bg-surface/50">
                  <td className="px-4 py-2 text-gray-500 whitespace-nowrap">
                    {new Date(t.submitted_at).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                  </td>
                  <td className="px-3 py-2 font-semibold text-white">{t.symbol}</td>
                  <td className="px-3 py-2">
                    <span className={clsx('px-1.5 py-0.5 rounded text-[10px] font-bold uppercase', SIDE_COLORS[t.side])}>
                      {t.side}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-right text-gray-300">{t.qty}</td>
                  <td className="px-3 py-2 text-right text-gray-200">
                    {t.filled_avg_price ? `$${t.filled_avg_price.toFixed(2)}` : '—'}
                  </td>
                  <td className={clsx('px-3 py-2', STRATEGY_COLORS[t.strategy] ?? 'text-gray-400')}>
                    {t.strategy}
                  </td>
                  <td className="px-3 py-2 text-gray-500 hidden lg:table-cell max-w-xs truncate">
                    {t.reason}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
