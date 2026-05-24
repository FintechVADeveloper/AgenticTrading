import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import type { KPIs, ShelterCapacity } from '../../types'

interface KPIPanelProps {
  kpis: KPIs | null
  shelterCapacity?: ShelterCapacity[]
  coveragePct?: number
}

function KPICard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="bg-panel rounded-lg p-3 border border-border">
      <p className="text-xs text-gray-400 mb-1">{label}</p>
      <p className="text-xl font-bold">{value}</p>
      {sub && <p className="text-xs text-gray-500 mt-0.5">{sub}</p>}
    </div>
  )
}

export function KPIPanel({ kpis, shelterCapacity, coveragePct }: KPIPanelProps) {
  if (!kpis) return <div className="text-gray-400 text-sm p-4">Loading KPIs...</div>

  return (
    <div className="space-y-4">
      <h3 className="text-sm font-semibold text-gray-300">System KPIs</h3>
      <div className="grid grid-cols-2 gap-2">
        <KPICard label="Evacuation Zones" value={kpis.zone_count} sub={`${kpis.mandatory_zones} mandatory`} />
        <KPICard label="Population at Risk" value={kpis.total_population_at_risk.toLocaleString()} sub={`${kpis.mandatory_population.toLocaleString()} mandatory`} />
        <KPICard label="Shelter Utilization" value={`${kpis.shelter_utilization_pct}%`} sub={`${kpis.total_shelter_occupancy}/${kpis.total_shelter_capacity}`} />
        <KPICard label="Assets Tracked" value={kpis.asset_count} sub={`${kpis.facility_count} facilities`} />
        {coveragePct !== undefined && (
          <KPICard label="Shelter Coverage" value={`${coveragePct}%`} sub="Within 15 min" />
        )}
        <KPICard label="Hazard Events" value={kpis.hazard_event_count} sub="Historical" />
      </div>

      {shelterCapacity && shelterCapacity.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-400 mb-2">Shelter Capacity</h4>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={shelterCapacity} layout="vertical" margin={{ left: 0, right: 8, top: 0, bottom: 0 }}>
              <XAxis type="number" tick={{ fill: '#9ca3af', fontSize: 10 }} />
              <YAxis type="category" dataKey="name" width={100} tick={{ fill: '#9ca3af', fontSize: 9 }} />
              <Tooltip
                contentStyle={{ background: '#1a2332', border: '1px solid #2a3548', borderRadius: 8, fontSize: 12 }}
              />
              <Bar dataKey="occupancy" name="Occupancy" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              <Bar dataKey="capacity" name="Capacity" fill="#2a3548" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}
