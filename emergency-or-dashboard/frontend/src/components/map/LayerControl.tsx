import { Layers, Eye, EyeOff } from 'lucide-react'

export interface LayerVisibility {
  zones: boolean
  shelters: boolean
  facilities: boolean
  hazards: boolean
  roads: boolean
  heatmap: boolean
  isochrones: boolean
  suggestions: boolean
  coverageGaps: boolean
}

interface LayerControlProps {
  layers: LayerVisibility
  onChange: (layers: LayerVisibility) => void
  hazardFilter: string
  onHazardFilterChange: (v: string) => void
}

export function LayerControl({ layers, onChange, hazardFilter, onHazardFilterChange }: LayerControlProps) {
  const toggle = (key: keyof LayerVisibility) => {
    onChange({ ...layers, [key]: !layers[key] })
  }

  const items: { key: keyof LayerVisibility; label: string; color: string }[] = [
    { key: 'zones', label: 'Evacuation Zones', color: '#ef4444' },
    { key: 'shelters', label: 'Shelters', color: '#22c55e' },
    { key: 'facilities', label: 'Facilities', color: '#3b82f6' },
    { key: 'hazards', label: 'Hazard Events', color: '#f59e0b' },
    { key: 'roads', label: 'Road Network', color: '#6b7280' },
    { key: 'heatmap', label: 'Hazard Heatmap', color: '#f97316' },
    { key: 'isochrones', label: 'Travel Time Rings', color: '#8b5cf6' },
    { key: 'suggestions', label: 'Suggested Shelters', color: '#06b6d4' },
    { key: 'coverageGaps', label: 'Coverage Gaps', color: '#dc2626' },
  ]

  return (
    <div className="bg-panel rounded-lg border border-border p-3 space-y-2">
      <div className="flex items-center gap-2 text-sm font-semibold text-gray-300">
        <Layers className="w-4 h-4" />
        Layers
      </div>
      {items.map(({ key, label, color }) => (
        <button
          key={key}
          onClick={() => toggle(key)}
          className="flex items-center gap-2 w-full text-left text-xs py-1 px-1 rounded hover:bg-border/50 transition-colors"
        >
          {layers[key] ? <Eye className="w-3 h-3 text-success" /> : <EyeOff className="w-3 h-3 text-gray-500" />}
          <span className="w-2 h-2 rounded-full shrink-0" style={{ background: color }} />
          <span className={layers[key] ? 'text-white' : 'text-gray-500'}>{label}</span>
        </button>
      ))}
      <div className="pt-2 border-t border-border">
        <label className="text-xs text-gray-400">Hazard filter</label>
        <select
          value={hazardFilter}
          onChange={(e) => onHazardFilterChange(e.target.value)}
          className="w-full mt-1 bg-surface border border-border rounded px-2 py-1 text-xs"
        >
          <option value="">All types</option>
          <option value="hurricane">Hurricane</option>
          <option value="flood">Flood</option>
          <option value="wildfire">Wildfire</option>
        </select>
      </div>
    </div>
  )
}
