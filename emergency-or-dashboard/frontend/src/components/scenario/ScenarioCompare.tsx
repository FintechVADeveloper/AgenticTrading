import type { KPIs } from '../../types'

interface ScenarioCompareProps {
  diff: Record<string, { baseline: unknown; proposed: unknown; delta?: number }>
  baselineName: string
  proposedName: string
}

export function ScenarioCompare({ diff, baselineName, proposedName }: ScenarioCompareProps) {
  const numericKeys = Object.entries(diff).filter(([, v]) => typeof v.delta === 'number')

  return (
    <div className="bg-panel rounded-lg border border-border p-3 space-y-2">
      <h3 className="text-sm font-semibold text-gray-300">
        Scenario Comparison: {baselineName} vs {proposedName}
      </h3>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-gray-400 border-b border-border">
              <th className="text-left py-1.5">Metric</th>
              <th className="text-right py-1.5">Baseline</th>
              <th className="text-right py-1.5">Proposed</th>
              <th className="text-right py-1.5">Delta</th>
            </tr>
          </thead>
          <tbody>
            {numericKeys.map(([key, val]) => (
              <tr key={key} className="border-b border-border/50">
                <td className="py-1.5 capitalize">{key.replace(/_/g, ' ')}</td>
                <td className="text-right py-1.5">{String(val.baseline)}</td>
                <td className="text-right py-1.5">{String(val.proposed)}</td>
                <td className={`text-right py-1.5 font-medium ${
                  (val.delta ?? 0) > 0 ? 'text-warning' : (val.delta ?? 0) < 0 ? 'text-success' : 'text-gray-400'
                }`}>
                  {val.delta !== undefined ? (val.delta > 0 ? '+' : '') + val.delta : '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
