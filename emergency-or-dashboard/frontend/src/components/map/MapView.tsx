import { useRef, useEffect, useCallback, useState } from 'react'
import maplibregl from 'maplibre-gl'
import MapboxDraw from '@mapbox/mapbox-gl-draw'
import type { MapLayers, HeatmapPoint, OptimizationSuggestion, MapHighlight } from '../../types'
import type { LayerVisibility } from './LayerControl'

interface MapViewProps {
  layers: MapLayers | null
  layerVisibility: LayerVisibility
  heatmapPoints: HeatmapPoint[]
  suggestions: OptimizationSuggestion[]
  coverageGaps: { lng: number; lat: number; name?: string }[]
  highlights: MapHighlight[]
  drawMode: boolean
  onZonesChange: (geojson: GeoJSON.FeatureCollection) => void
  onShelterClick: (id: string) => void
  mapCenter: [number, number]
  mapZoom: number
}

const ZONE_COLORS: Record<string, string> = {
  mandatory: '#ef4444',
  advisory: '#f59e0b',
}

export function MapView({
  layers,
  layerVisibility,
  heatmapPoints,
  suggestions,
  coverageGaps,
  highlights,
  drawMode,
  onZonesChange,
  onShelterClick,
  mapCenter,
  mapZoom,
}: MapViewProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef = useRef<maplibregl.Map | null>(null)
  const drawRef = useRef<MapboxDraw | null>(null)
  const [mapReady, setMapReady] = useState(false)

  const upsertSource = useCallback((map: maplibregl.Map, id: string, data: GeoJSON.GeoJSON) => {
    if (map.getSource(id)) {
      (map.getSource(id) as maplibregl.GeoJSONSource).setData(data as GeoJSON.FeatureCollection)
    } else {
      map.addSource(id, { type: 'geojson', data: data as GeoJSON.FeatureCollection })
    }
  }, [])

  // Init map
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: {
        version: 8,
        sources: {
          osm: {
            type: 'raster',
            tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
            tileSize: 256,
            attribution: '© OpenStreetMap',
          },
        },
        layers: [{ id: 'osm', type: 'raster', source: 'osm' }],
      },
      center: mapCenter,
      zoom: mapZoom,
    })

    map.addControl(new maplibregl.NavigationControl(), 'top-right')

    const draw = new MapboxDraw({
      displayControlsDefault: false,
      controls: { polygon: true, trash: true },
      defaultMode: 'simple_select',
    })
    map.addControl(draw as unknown as maplibregl.IControl, 'top-left')
    drawRef.current = draw

    map.on('load', () => setMapReady(true))
    map.on('draw.create', () => {
      const data = draw.getAll()
      onZonesChange(data as GeoJSON.FeatureCollection)
    })
    map.on('draw.update', () => {
      const data = draw.getAll()
      onZonesChange(data as GeoJSON.FeatureCollection)
    })
    map.on('draw.delete', () => {
      const data = draw.getAll()
      onZonesChange(data as GeoJSON.FeatureCollection)
    })

    map.on('click', 'shelters-circles', (e) => {
      const f = e.features?.[0]
      if (f?.properties?.id) onShelterClick(String(f.properties.id))
    })
    map.on('mouseenter', 'shelters-circles', () => { map.getCanvas().style.cursor = 'pointer' })
    map.on('mouseleave', 'shelters-circles', () => { map.getCanvas().style.cursor = '' })

    mapRef.current = map
    return () => { map.remove(); mapRef.current = null }
  }, [mapCenter, mapZoom, onZonesChange, onShelterClick])

  // Toggle draw mode
  useEffect(() => {
    const draw = drawRef.current
    const map = mapRef.current
    if (!draw || !map) return
    if (drawMode) {
      draw.changeMode('draw_polygon')
    } else {
      draw.changeMode('simple_select')
    }
  }, [drawMode])

  // Update layers
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady || !layers) return

    // Zones
    if (layerVisibility.zones && layers.zones) {
      upsertSource(map, 'zones', layers.zones as GeoJSON.FeatureCollection)
      if (!map.getLayer('zones-fill')) {
        map.addLayer({
          id: 'zones-fill', type: 'fill', source: 'zones',
          paint: {
            'fill-color': ['match', ['get', 'level'], 'mandatory', ZONE_COLORS.mandatory, 'advisory', ZONE_COLORS.advisory, '#6b7280'],
            'fill-opacity': 0.25,
          },
        })
        map.addLayer({
          id: 'zones-line', type: 'line', source: 'zones',
          paint: { 'line-color': ['match', ['get', 'level'], 'mandatory', ZONE_COLORS.mandatory, 'advisory', ZONE_COLORS.advisory, '#6b7280'], 'line-width': 2 },
        })
      }
      map.setLayoutProperty('zones-fill', 'visibility', 'visible')
      map.setLayoutProperty('zones-line', 'visibility', 'visible')
    } else if (map.getLayer('zones-fill')) {
      map.setLayoutProperty('zones-fill', 'visibility', 'none')
      map.setLayoutProperty('zones-line', 'visibility', 'none')
    }

    // Shelters
    if (layerVisibility.shelters && layers.shelters) {
      upsertSource(map, 'shelters', layers.shelters as GeoJSON.FeatureCollection)
      if (!map.getLayer('shelters-circles')) {
        map.addLayer({
          id: 'shelters-circles', type: 'circle', source: 'shelters',
          paint: { 'circle-radius': 8, 'circle-color': '#22c55e', 'circle-stroke-width': 2, 'circle-stroke-color': '#fff' },
        })
        map.addLayer({
          id: 'shelters-labels', type: 'symbol', source: 'shelters',
          layout: { 'text-field': ['get', 'name'], 'text-size': 10, 'text-offset': [0, 1.2] },
          paint: { 'text-color': '#fff', 'text-halo-color': '#000', 'text-halo-width': 1 },
        })
      }
      map.setLayoutProperty('shelters-circles', 'visibility', 'visible')
      map.setLayoutProperty('shelters-labels', 'visibility', 'visible')
    } else if (map.getLayer('shelters-circles')) {
      map.setLayoutProperty('shelters-circles', 'visibility', 'none')
      map.setLayoutProperty('shelters-labels', 'visibility', 'none')
    }

    // Facilities
    if (layerVisibility.facilities && layers.facilities) {
      upsertSource(map, 'facilities', layers.facilities as GeoJSON.FeatureCollection)
      if (!map.getLayer('facilities-circles')) {
        map.addLayer({
          id: 'facilities-circles', type: 'circle', source: 'facilities',
          paint: { 'circle-radius': 6, 'circle-color': '#3b82f6', 'circle-stroke-width': 1, 'circle-stroke-color': '#fff' },
        })
      }
      map.setLayoutProperty('facilities-circles', 'visibility', 'visible')
    } else if (map.getLayer('facilities-circles')) {
      map.setLayoutProperty('facilities-circles', 'visibility', 'none')
    }

    // Hazards
    if (layerVisibility.hazards && layers.hazards) {
      upsertSource(map, 'hazards', layers.hazards as GeoJSON.FeatureCollection)
      if (!map.getLayer('hazards-circles')) {
        map.addLayer({
          id: 'hazards-circles', type: 'circle', source: 'hazards',
          paint: {
            'circle-radius': ['*', ['get', 'severity'], 3],
            'circle-color': '#f59e0b',
            'circle-opacity': 0.7,
          },
        })
      }
      map.setLayoutProperty('hazards-circles', 'visibility', 'visible')
    } else if (map.getLayer('hazards-circles')) {
      map.setLayoutProperty('hazards-circles', 'visibility', 'none')
    }

    // Roads
    if (layerVisibility.roads && layers.roads) {
      upsertSource(map, 'roads', layers.roads as GeoJSON.FeatureCollection)
      if (!map.getLayer('roads-line')) {
        map.addLayer({
          id: 'roads-line', type: 'line', source: 'roads',
          paint: { 'line-color': '#6b7280', 'line-width': 2, 'line-opacity': 0.6 },
        })
      }
      map.setLayoutProperty('roads-line', 'visibility', 'visible')
    } else if (map.getLayer('roads-line')) {
      map.setLayoutProperty('roads-line', 'visibility', 'none')
    }
  }, [layers, layerVisibility, mapReady, upsertSource])

  // Heatmap
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return

    const fc: GeoJSON.FeatureCollection = {
      type: 'FeatureCollection',
      features: heatmapPoints.map((p) => ({
        type: 'Feature',
        properties: { weight: p.weight },
        geometry: { type: 'Point', coordinates: [p.lng, p.lat] },
      })),
    }

    if (layerVisibility.heatmap && heatmapPoints.length > 0) {
      upsertSource(map, 'heatmap', fc)
      if (!map.getLayer('heatmap-circles')) {
        map.addLayer({
          id: 'heatmap-circles', type: 'circle', source: 'heatmap',
          paint: {
            'circle-radius': ['*', ['get', 'weight'], 6],
            'circle-color': '#f97316',
            'circle-opacity': 0.4,
            'circle-blur': 0.6,
          },
        })
      }
      map.setLayoutProperty('heatmap-circles', 'visibility', 'visible')
    } else if (map.getLayer('heatmap-circles')) {
      map.setLayoutProperty('heatmap-circles', 'visibility', 'none')
    }
  }, [heatmapPoints, layerVisibility.heatmap, mapReady, upsertSource])

  // Suggestions
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return

    const fc: GeoJSON.FeatureCollection = {
      type: 'FeatureCollection',
      features: suggestions.map((s) => ({
        type: 'Feature',
        properties: { id: s.id, name: s.name },
        geometry: { type: 'Point', coordinates: [s.lng, s.lat] },
      })),
    }

    if (layerVisibility.suggestions && suggestions.length > 0) {
      upsertSource(map, 'suggestions', fc)
      if (!map.getLayer('suggestions-circles')) {
        map.addLayer({
          id: 'suggestions-circles', type: 'circle', source: 'suggestions',
          paint: { 'circle-radius': 10, 'circle-color': '#06b6d4', 'circle-stroke-width': 2, 'circle-stroke-color': '#fff' },
        })
      }
      map.setLayoutProperty('suggestions-circles', 'visibility', 'visible')
    } else if (map.getLayer('suggestions-circles')) {
      map.setLayoutProperty('suggestions-circles', 'visibility', 'none')
    }
  }, [suggestions, layerVisibility.suggestions, mapReady, upsertSource])

  // Coverage gaps
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return

    const fc: GeoJSON.FeatureCollection = {
      type: 'FeatureCollection',
      features: coverageGaps.map((g) => ({
        type: 'Feature',
        properties: { name: g.name },
        geometry: { type: 'Point', coordinates: [g.lng, g.lat] },
      })),
    }

    if (layerVisibility.coverageGaps && coverageGaps.length > 0) {
      upsertSource(map, 'gaps', fc)
      if (!map.getLayer('gaps-circles')) {
        map.addLayer({
          id: 'gaps-circles', type: 'circle', source: 'gaps',
          paint: { 'circle-radius': 12, 'circle-color': '#dc2626', 'circle-opacity': 0.5, 'circle-stroke-width': 2, 'circle-stroke-color': '#fff' },
        })
      }
      map.setLayoutProperty('gaps-circles', 'visibility', 'visible')
    } else if (map.getLayer('gaps-circles')) {
      map.setLayoutProperty('gaps-circles', 'visibility', 'none')
    }
  }, [coverageGaps, layerVisibility.coverageGaps, mapReady, upsertSource])

  // Highlights
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapReady) return

    const highlightIds = highlights.flatMap((h) => h.ids)
    if (map.getLayer('shelters-circles')) {
      map.setPaintProperty('shelters-circles', 'circle-color', [
        'case',
        ['in', ['get', 'id'], ['literal', highlightIds]],
        '#fbbf24',
        '#22c55e',
      ])
    }
  }, [highlights, mapReady])

  return <div ref={containerRef} className="w-full h-full rounded-lg overflow-hidden" />
}
