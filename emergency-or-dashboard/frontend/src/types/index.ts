export interface KPIs {
  zone_count: number
  mandatory_zones: number
  advisory_zones: number
  total_population_at_risk: number
  mandatory_population: number
  total_shelter_capacity: number
  total_shelter_occupancy: number
  shelter_utilization_pct: number
  shelter_count: number
  facility_count: number
  asset_count: number
  hazard_event_count: number
  avg_travel_time_min?: number
  coverage_gap_pct?: number
}

export interface GeoJSONFeatureCollection {
  type: 'FeatureCollection'
  features: GeoJSONFeature[]
}

export interface GeoJSONFeature {
  type: 'Feature'
  properties: Record<string, unknown>
  geometry: {
    type: string
    coordinates: number[] | number[][] | number[][][]
  }
}

export interface MapLayers {
  zones: GeoJSONFeatureCollection
  shelters: GeoJSONFeatureCollection
  facilities: GeoJSONFeatureCollection
  hazards: GeoJSONFeatureCollection
  roads: GeoJSONFeatureCollection
}

export interface Scenario {
  id: string
  name: string
  description: string
  is_baseline: boolean
  data: Record<string, unknown>
  kpis: KPIs
  created_at?: string
  updated_at?: string
}

export interface Asset {
  id: string
  name: string
  type: string
  category: string
  facility_id?: string
  status: string
  quantity: number
}

export interface HeatmapPoint {
  lng: number
  lat: number
  weight: number
  type?: string
  timestamp?: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  highlights?: { layer: string; ids: string[] }[]
}

export interface MapHighlight {
  layer: string
  ids: string[]
}

export interface ShelterCapacity {
  id: string
  name: string
  capacity: number
  occupancy: number
  utilization_pct: number
}

export interface OptimizationSuggestion {
  id: string
  name: string
  lng: number
  lat: number
  estimated_population_served: number
  score: number
  rationale: string
  estimated_coverage_improvement_pct: number
}
