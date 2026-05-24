import { Shield, Radio, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import clsx from 'clsx'

interface HeaderProps {
  connected: boolean
  activeScenario?: string
  viewMode: 'manager' | 'resident'
}

export function Header({ connected, activeScenario, viewMode }: HeaderProps) {
  return (
    <header className="flex items-center justify-between px-4 py-3 bg-panel border-b border-border shrink-0">
      <div className="flex items-center gap-3">
        <Shield className="w-6 h-6 text-accent" />
        <div>
          <h1 className="text-lg font-semibold leading-tight">Emergency OR Dashboard</h1>
          <p className="text-xs text-gray-400">
            {viewMode === 'manager' ? 'Evacuation & Asset Planning' : 'Resident Information Portal'}
          </p>
        </div>
      </div>

      <div className="flex items-center gap-4">
        {activeScenario && viewMode === 'manager' && (
          <span className="text-xs text-gray-400">
            Scenario: <span className="text-white">{activeScenario}</span>
          </span>
        )}
        <div className="flex items-center gap-1.5 text-xs">
          <Radio className={clsx('w-3.5 h-3.5', connected ? 'text-success' : 'text-gray-500')} />
          <span className={connected ? 'text-success' : 'text-gray-500'}>
            {connected ? 'Live' : 'Offline'}
          </span>
        </div>
        <Link
          to={viewMode === 'manager' ? '/resident' : '/'}
          className="flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-md bg-border hover:bg-accent/20 transition-colors"
        >
          <Users className="w-3.5 h-3.5" />
          {viewMode === 'manager' ? 'Resident Portal' : 'Manager View'}
        </Link>
      </div>
    </header>
  )
}
