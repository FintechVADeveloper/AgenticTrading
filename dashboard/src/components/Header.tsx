import { Activity, Wifi, WifiOff } from 'lucide-react'
import type { Account, MarketConditions, PnLSummary } from '../types'
import { clsx } from 'clsx'

interface Props {
  connected: boolean
  account: Account | null
  market: MarketConditions | null
  pnlSummary: PnLSummary | null
}

export function Header({ connected, account, market, pnlSummary }: Props) {
  const pv = account?.portfolio_value ?? 0
  const cash = account?.cash ?? 0
  const trend = market?.market_trend ?? 'unknown'
  const regime = market?.volatility_regime ?? '—'
  const vix = market?.vix
  const todayPnl = pnlSummary?.daily_realized_pnl ?? 0
  const cumulativePnl = pnlSummary?.cumulative_realized_pnl ?? 0

  return (
    <header className="flex items-center justify-between px-6 py-3 bg-panel border-b border-border">
      <div className="flex items-center gap-3">
        <Activity className="text-accent" size={22} />
        <h1 className="text-base font-semibold tracking-wide text-white">AgenticTrading</h1>
        <span className="text-xs text-gray-500 hidden sm:block">Multi-Agent Intraday System</span>
      </div>

      <div className="flex items-center gap-6 text-sm">
        {/* Market */}
        <div className="hidden md:flex items-center gap-4 text-gray-400">
          {vix !== undefined && (
            <Chip label="VIX" value={vix.toFixed(1)} color={vix > 30 ? 'red' : vix > 20 ? 'yellow' : 'green'} />
          )}
          <Chip
            label="Trend"
            value={trend}
            color={trend === 'bullish' ? 'green' : trend === 'bearish' ? 'red' : 'gray'}
          />
          <span className="text-gray-600 text-xs">{regime.replace(/_/g, ' ')}</span>
        </div>

        {/* Account */}
        {account && (
          <div className="flex items-center gap-4 text-gray-300 text-xs">
            <div>
              <span className="text-gray-500">Portfolio </span>
              <span className="font-semibold text-white">${pv.toLocaleString('en-US', { maximumFractionDigits: 0 })}</span>
            </div>
            <div>
              <span className="text-gray-500">Cash </span>
              <span>${cash.toLocaleString('en-US', { maximumFractionDigits: 0 })}</span>
            </div>
            <div>
              <span className="text-gray-500">Today P&L </span>
              <span className={clsx('font-semibold', todayPnl >= 0 ? 'text-green-400' : 'text-red-400')}>
                {todayPnl >= 0 ? '+' : ''}${todayPnl.toFixed(2)}
              </span>
            </div>
            <div>
              <span className="text-gray-500">Cumulative P&L </span>
              <span className={clsx('font-semibold', cumulativePnl >= 0 ? 'text-green-400' : 'text-red-400')}>
                {cumulativePnl >= 0 ? '+' : ''}${cumulativePnl.toFixed(2)}
              </span>
            </div>
            {account.simulation && (
              <span className="px-2 py-0.5 rounded bg-yellow-900/40 text-yellow-400 text-xs">SIM</span>
            )}
          </div>
        )}

        {/* WS status */}
        <div className={clsx('flex items-center gap-1.5 text-xs', connected ? 'text-green-400' : 'text-red-400')}>
          {connected ? <Wifi size={14} /> : <WifiOff size={14} />}
          <span>{connected ? 'Live' : 'Reconnecting…'}</span>
        </div>
      </div>
    </header>
  )
}

function Chip({ label, value, color }: { label: string; value: string; color: string }) {
  const colors: Record<string, string> = {
    green: 'text-green-400',
    red: 'text-red-400',
    yellow: 'text-yellow-400',
    gray: 'text-gray-400',
  }
  return (
    <div className="flex items-center gap-1">
      <span className="text-gray-600">{label}</span>
      <span className={clsx('font-semibold', colors[color] ?? 'text-gray-300')}>{value}</span>
    </div>
  )
}
