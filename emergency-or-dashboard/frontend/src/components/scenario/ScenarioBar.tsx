import { Save, FolderOpen, GitCompare, Download, Plus } from 'lucide-react'
import type { Scenario } from '../../types'

interface ScenarioBarProps {
  scenarios: Scenario[]
  activeId: string
  onSelect: (id: string) => void
  onSave: () => void
  onNew: () => void
  onCompare: () => void
  onExport: () => void
  compareMode: boolean
  compareTarget: string
  onCompareTargetChange: (id: string) => void
}

export function ScenarioBar({
  scenarios,
  activeId,
  onSelect,
  onSave,
  onNew,
  onCompare,
  onExport,
  compareMode,
  compareTarget,
  onCompareTargetChange,
}: ScenarioBarProps) {
  return (
    <div className="bg-panel rounded-lg border border-border p-3 space-y-2">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-300">Scenarios</h3>
        <div className="flex gap-1">
          <button onClick={onNew} className="p-1.5 rounded hover:bg-border" title="New scenario">
            <Plus className="w-4 h-4" />
          </button>
          <button onClick={onSave} className="p-1.5 rounded hover:bg-border" title="Save scenario">
            <Save className="w-4 h-4" />
          </button>
          <button onClick={onCompare} className="p-1.5 rounded hover:bg-border" title="Compare scenarios">
            <GitCompare className="w-4 h-4" />
          </button>
          <button onClick={onExport} className="p-1.5 rounded hover:bg-border" title="Export GeoJSON">
            <Download className="w-4 h-4" />
          </button>
        </div>
      </div>

      <select
        value={activeId}
        onChange={(e) => onSelect(e.target.value)}
        className="w-full bg-surface border border-border rounded px-2 py-1.5 text-sm"
      >
        {scenarios.map((s) => (
          <option key={s.id} value={s.id}>
            {s.name}{s.is_baseline ? ' (baseline)' : ''}
          </option>
        ))}
      </select>

      {compareMode && (
        <div>
          <label className="text-xs text-gray-400">Compare with</label>
          <select
            value={compareTarget}
            onChange={(e) => onCompareTargetChange(e.target.value)}
            className="w-full mt-1 bg-surface border border-border rounded px-2 py-1.5 text-sm"
          >
            {scenarios.filter((s) => s.id !== activeId).map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
        </div>
      )}
    </div>
  )
}
