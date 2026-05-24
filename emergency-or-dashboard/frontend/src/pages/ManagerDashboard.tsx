import { useState, useCallback, useEffect } from 'react'
import { Pencil, Zap, RefreshCw } from 'lucide-react'
import { Header } from '../components/Header'
import { MapView } from '../components/map/MapView'
import { LayerControl, type LayerVisibility } from '../components/map/LayerControl'
import { KPIPanel } from '../components/kpi/KPIPanel'
import { ScenarioBar } from '../components/scenario/ScenarioBar'
import { AssetPanel } from '../components/scenario/AssetPanel'
import { ChatPanel } from '../components/agent/ChatPanel'
import { ScenarioCompare } from '../components/scenario/ScenarioCompare'
import { useApi, apiPost, apiPut } from '../hooks/useApi'
import { useWebSocket } from '../hooks/useWebSocket'
import type {
  MapLayers, KPIs, Scenario, Asset, HeatmapPoint,
  OptimizationSuggestion, MapHighlight, ShelterCapacity,
} from '../types'

const DEFAULT_LAYERS: LayerVisibility = {
  zones: true, shelters: true, facilities: true, hazards: true,
  roads: true, heatmap: true, isochrones: false, suggestions: false, coverageGaps: false,
}

export function ManagerDashboard() {
  const [activeScenarioId, setActiveScenarioId] = useState('baseline')
  const [layerVisibility, setLayerVisibility] = useState<LayerVisibility>(DEFAULT_LAYERS)
  const [hazardFilter, setHazardFilter] = useState('')
  const [drawMode, setDrawMode] = useState(false)
  const [compareMode, setCompareMode] = useState(false)
  const [compareTarget, setCompareTarget] = useState('')
  const [compareDiff, setCompareDiff] = useState<Record<string, { baseline: unknown; proposed: unknown; delta?: number }> | null>(null)
  const [highlights, setHighlights] = useState<MapHighlight[]>([])
  const [selectedAssetId, setSelectedAssetId] = useState<string | null>(null)
  const [suggestions, setSuggestions] = useState<OptimizationSuggestion[]>([])
  const [coverageGaps, setCoverageGaps] = useState<{ lng: number; lat: number; name?: string }[]>([])
  const [coveragePct, setCoveragePct] = useState<number | undefined>()
  const [kpis, setKpis] = useState<KPIs | null>(null)
  const [mapConfig, setMapConfig] = useState({ center: [-80.200, 25.755] as [number, number], zoom: 12 })

  const scenarioQs = activeScenarioId ? `?scenario_id=${activeScenarioId}` : ''
  const { data: scenarios, refetch: refetchScenarios } = useApi<Scenario[]>('/api/scenarios')
  const { data: layers, refetch: refetchLayers } = useApi<MapLayers>(`/api/geo/layers${scenarioQs}`)
  const { data: assets, refetch: refetchAssets } = useApi<Asset[]>(`/api/assets${scenarioQs}`)
  const { data: heatmapData } = useApi<{ points: HeatmapPoint[] }>(
    `/api/geo/heatmap${scenarioQs}${hazardFilter ? `${scenarioQs ? '&' : '?'}hazard_type=${hazardFilter}` : ''}`
  )
  const { data: shelterCapacity } = useApi<ShelterCapacity[]>(`/api/geo/shelter-capacity${scenarioQs}`)

  const activeScenario = scenarios?.find((s) => s.id === activeScenarioId)

  const handleWsMessage = useCallback((data: unknown) => {
    const msg = data as { type: string; data: KPIs }
    if (msg.type === 'kpi_snapshot' || msg.type === 'heartbeat') {
      setKpis(msg.data)
    }
  }, [])

  const { connected, send } = useWebSocket(
    `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`,
    handleWsMessage,
  )

  useEffect(() => {
    fetch('/api/config').then((r) => r.json()).then((c) => {
      setMapConfig({ center: c.map_center, zoom: c.map_zoom })
    })
  }, [])

  useEffect(() => {
    if (activeScenario?.kpis) setKpis(activeScenario.kpis)
    else {
      fetch(`/api/geo/kpis${scenarioQs}`).then((r) => r.json()).then(setKpis)
    }
  }, [activeScenario, activeScenarioId, scenarioQs])

  const handleZonesChange = async (geojson: GeoJSON.FeatureCollection) => {
    const features = geojson.features.map((f, i) => ({
      ...f,
      properties: {
        ...f.properties,
        id: f.properties?.id || `zone-drawn-${i}`,
        name: f.properties?.name || `Drawn Zone ${i + 1}`,
        level: f.properties?.level || 'advisory',
        population: f.properties?.population || 1000,
        status: 'active',
      },
    }))

    await apiPut(`/api/scenarios/${activeScenarioId}`, {
      zones: { type: 'FeatureCollection', features },
    })
    refetchLayers()
    refetchScenarios()
    send({ type: 'refresh_kpis', scenario_id: activeScenarioId })
  }

  const handleSaveScenario = async () => {
    const name = prompt('Scenario name:', `Scenario ${new Date().toLocaleDateString()}`)
    if (!name) return
    await apiPost('/api/scenarios', {
      name,
      description: 'Saved from dashboard',
      zones: layers?.zones,
      shelters: layers?.shelters,
    })
    refetchScenarios()
  }

  const handleNewScenario = async () => {
    const name = prompt('New scenario name:')
    if (!name) return
    const resp = await apiPost<Scenario>('/api/scenarios', { name, description: 'New scenario' })
    setActiveScenarioId(resp.id)
    refetchScenarios()
    refetchLayers()
  }

  const handleCompare = async () => {
    if (!compareMode) {
      setCompareMode(true)
      return
    }
    if (!compareTarget) return
    const resp = await fetch(`/api/scenarios/${activeScenarioId}/compare/${compareTarget}`)
    const data = await resp.json()
    setCompareDiff(data.kpi_diff)
  }

  const handleExport = async () => {
    const resp = await fetch(`/api/scenarios/${activeScenarioId}/export`)
    const data = await resp.json()
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `scenario-${activeScenarioId}.geojson`
    a.click()
  }

  const handleOptimize = async () => {
    const resp = await apiPost<{ suggestions: OptimizationSuggestion[]; coverage_before_pct: number; coverage_after_est_pct: number }>(
      `/api/analytics/optimize-shelters${scenarioQs}`,
      { num_suggestions: 3, max_travel_minutes: 15 },
    )
    setSuggestions(resp.suggestions)
    setCoveragePct(resp.coverage_after_est_pct)
    setLayerVisibility((l) => ({ ...l, suggestions: true }))
  }

  const handleCoverage = async () => {
    const resp = await fetch(`/api/geo/coverage${scenarioQs}&max_minutes=15`)
    const data = await resp.json()
    setCoveragePct(data.coverage_pct)
    setCoverageGaps(data.uncovered.map((u: { lng: number; lat: number; name?: string }) => ({
      lng: u.lng, lat: u.lat, name: u.name,
    })))
    setLayerVisibility((l) => ({ ...l, coverageGaps: true }))
  }

  return (
    <div className="flex flex-col h-screen bg-surface overflow-hidden">
      <Header connected={connected} activeScenario={activeScenario?.name} viewMode="manager" />

      <div className="flex flex-1 overflow-hidden">
        {/* Left sidebar */}
        <aside className="w-64 shrink-0 overflow-y-auto p-3 space-y-3 border-r border-border">
          <ScenarioBar
            scenarios={scenarios ?? []}
            activeId={activeScenarioId}
            onSelect={(id) => { setActiveScenarioId(id); refetchLayers() }}
            onSave={handleSaveScenario}
            onNew={handleNewScenario}
            onCompare={handleCompare}
            onExport={handleExport}
            compareMode={compareMode}
            compareTarget={compareTarget}
            onCompareTargetChange={setCompareTarget}
          />
          <LayerControl
            layers={layerVisibility}
            onChange={setLayerVisibility}
            hazardFilter={hazardFilter}
            onHazardFilterChange={setHazardFilter}
          />
          <div className="flex gap-2">
            <button
              onClick={() => setDrawMode(!drawMode)}
              className={`flex-1 flex items-center justify-center gap-1.5 py-2 rounded text-xs font-medium ${
                drawMode ? 'bg-accent text-white' : 'bg-panel border border-border hover:bg-border'
              }`}
            >
              <Pencil className="w-3.5 h-3.5" />
              {drawMode ? 'Drawing...' : 'Edit Zones'}
            </button>
            <button onClick={handleOptimize}
              className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded text-xs font-medium bg-panel border border-border hover:bg-border">
              <Zap className="w-3.5 h-3.5" />
              Optimize
            </button>
          </div>
          <button onClick={handleCoverage}
            className="w-full flex items-center justify-center gap-1.5 py-2 rounded text-xs font-medium bg-panel border border-border hover:bg-border">
            <RefreshCw className="w-3.5 h-3.5" />
            Coverage Analysis
          </button>
        </aside>

        {/* Map center */}
        <div className="flex-1 relative min-w-0">
          <MapView
            layers={layers}
            layerVisibility={layerVisibility}
            heatmapPoints={heatmapData?.points ?? []}
            suggestions={suggestions}
            coverageGaps={coverageGaps}
            highlights={highlights}
            drawMode={drawMode}
            onZonesChange={handleZonesChange}
            onShelterClick={() => {}}
            mapCenter={mapConfig.center}
            mapZoom={mapConfig.zoom}
          />
        </div>

        {/* Right sidebar */}
        <aside className="w-80 shrink-0 overflow-y-auto p-3 space-y-3 border-l border-border flex flex-col">
          <KPIPanel kpis={kpis} shelterCapacity={shelterCapacity ?? undefined} coveragePct={coveragePct} />
          {compareDiff && (
            <ScenarioCompare
              diff={compareDiff}
              baselineName={activeScenario?.name ?? 'Baseline'}
              proposedName={scenarios?.find((s) => s.id === compareTarget)?.name ?? 'Proposed'}
            />
          )}
          <div className="flex-1 min-h-[200px]">
            <AssetPanel
              assets={assets ?? []}
              onRefresh={refetchAssets}
              selectedId={selectedAssetId}
              onSelect={setSelectedAssetId}
              scenarioId={activeScenarioId}
            />
          </div>
          <div className="h-64 shrink-0">
            <ChatPanel scenarioId={activeScenarioId} onHighlights={setHighlights} />
          </div>
        </aside>
      </div>
    </div>
  )
}
