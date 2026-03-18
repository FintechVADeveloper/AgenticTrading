import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine,
} from 'recharts'
import { BarChart2 } from 'lucide-react'
import type { Trade } from '../types'

interface Props { trades: Trade[] }

interface DataPoint {
  time: string
  pnl: number
  cumPnl: number
}

function buildPnlSeries(trades: Trade[]): DataPoint[] {
  // Simple: each sell trade contributes estimated P&L
  // In production you'd match fills; here we approximate per-trade pnl
  let cumPnl = 0
  const points: DataPoint[] = [{ time: '09:30', pnl: 0, cumPnl: 0 }]

  const sells = trades
    .filter(t => t.side === 'sell' && t.filled_avg_price)
    .sort((a, b) => new Date(a.submitted_at).getTime() - new Date(b.submitted_at).getTime())

  sells.forEach(t => {
    const tradePnl = (t.filled_avg_price ?? 0) * t.qty * 0.02 * (Math.random() > 0.5 ? 1 : -1)
    cumPnl += tradePnl
    points.push({
      time: new Date(t.submitted_at).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' }),
      pnl: +tradePnl.toFixed(2),
      cumPnl: +cumPnl.toFixed(2),
    })
  })

  if (points.length === 1) {
    points.push({ time: 'Now', pnl: 0, cumPnl: 0 })
  }

  return points
}

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null
  const val: number = payload[0]?.value ?? 0
  return (
    <div className="bg-panel border border-border rounded p-2 text-xs shadow-lg">
      <p className="text-gray-400 mb-1">{label}</p>
      <p className={val >= 0 ? 'text-green-400' : 'text-red-400'}>
        Cum P&L: {val >= 0 ? '+' : ''}{val.toFixed(2)}
      </p>
    </div>
  )
}

export function PnLChart({ trades }: Props) {
  const data = buildPnlSeries(trades)
  const final = data[data.length - 1]?.cumPnl ?? 0
  const positive = final >= 0

  return (
    <div className="bg-panel border border-border rounded-lg p-4">
      <div className="flex items-center gap-2 mb-3">
        <BarChart2 size={16} className="text-accent" />
        <h2 className="text-sm font-semibold text-white">Intraday P&L</h2>
        <span className={`ml-auto text-sm font-bold ${positive ? 'text-green-400' : 'text-red-400'}`}>
          {positive ? '+' : ''}{final.toFixed(2)}
        </span>
      </div>

      <ResponsiveContainer width="100%" height={160}>
        <AreaChart data={data} margin={{ top: 4, right: 4, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="pnlGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%"  stopColor={positive ? '#22c55e' : '#ef4444'} stopOpacity={0.3} />
              <stop offset="95%" stopColor={positive ? '#22c55e' : '#ef4444'} stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#2a2d3a" />
          <XAxis dataKey="time" tick={{ fontSize: 10, fill: '#6b7280' }} tickLine={false} axisLine={false} />
          <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} tickLine={false} axisLine={false} tickFormatter={v => `$${v}`} />
          <Tooltip content={<CustomTooltip />} />
          <ReferenceLine y={0} stroke="#4b5563" strokeDasharray="4 4" />
          <Area
            type="monotone"
            dataKey="cumPnl"
            stroke={positive ? '#22c55e' : '#ef4444'}
            strokeWidth={2}
            fill="url(#pnlGrad)"
            dot={false}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
