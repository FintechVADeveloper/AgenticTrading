import { useState } from 'react'
import { MapPin, AlertTriangle, Home, Navigation } from 'lucide-react'
import { Header } from '../components/Header'
import { apiPost } from '../hooks/useApi'

interface LookupResult {
  address: string
  lat: number
  lng: number
  zone: { name: string; level: string; population?: number } | null
  nearest_shelter: { name: string; distance_km: number; capacity: number; occupancy: number } | null
}

const SAMPLE_ADDRESSES = [
  '100 Coastal Highway',
  '200 Main Street',
  '300 North Avenue',
  '450 West Boulevard',
  '120 East Drive',
]

export function ResidentPortal() {
  const [address, setAddress] = useState('')
  const [result, setResult] = useState<LookupResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const lookup = async (addr: string) => {
    setLoading(true)
    setError(null)
    try {
      const resp = await apiPost<LookupResult>('/api/public/lookup', { address: addr })
      setResult(resp)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Lookup failed')
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col h-screen bg-surface">
      <Header connected={false} viewMode="resident" />

      <main className="flex-1 overflow-y-auto p-6 max-w-2xl mx-auto w-full">
        <div className="text-center mb-8">
          <h2 className="text-2xl font-bold mb-2">Evacuation Zone Lookup</h2>
          <p className="text-gray-400 text-sm">
            Enter your address to check if you are in an evacuation zone and find the nearest shelter.
          </p>
        </div>

        <div className="flex gap-2 mb-4">
          <input
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && lookup(address)}
            placeholder="Enter your address..."
            className="flex-1 bg-panel border border-border rounded-lg px-4 py-3 text-sm"
          />
          <button
            onClick={() => lookup(address)}
            disabled={loading}
            className="px-6 py-3 bg-accent rounded-lg text-sm font-medium hover:bg-accent/80 disabled:opacity-50"
          >
            {loading ? 'Searching...' : 'Look Up'}
          </button>
        </div>

        <div className="mb-6">
          <p className="text-xs text-gray-500 mb-2">Try a sample address:</p>
          <div className="flex flex-wrap gap-2">
            {SAMPLE_ADDRESSES.map((a) => (
              <button key={a} onClick={() => { setAddress(a); lookup(a) }}
                className="text-xs px-3 py-1.5 bg-panel border border-border rounded-full hover:border-accent transition-colors">
                {a}
              </button>
            ))}
          </div>
        </div>

        {error && (
          <div className="bg-danger/10 border border-danger/30 rounded-lg p-4 text-sm text-danger mb-4">
            {error}
          </div>
        )}

        {result && (
          <div className="space-y-4">
            <div className="bg-panel rounded-lg border border-border p-4">
              <div className="flex items-center gap-2 mb-2">
                <MapPin className="w-5 h-5 text-accent" />
                <span className="font-medium">{result.address}</span>
              </div>
              <p className="text-xs text-gray-400">Coordinates: {result.lat.toFixed(4)}, {result.lng.toFixed(4)}</p>
            </div>

            {result.zone ? (
              <div className={`rounded-lg border p-4 ${
                result.zone.level === 'mandatory'
                  ? 'bg-danger/10 border-danger/40'
                  : 'bg-warning/10 border-warning/40'
              }`}>
                <div className="flex items-center gap-2 mb-2">
                  <AlertTriangle className={`w-5 h-5 ${result.zone.level === 'mandatory' ? 'text-danger' : 'text-warning'}`} />
                  <span className="font-semibold">
                    {result.zone.level === 'mandatory' ? 'Mandatory Evacuation' : 'Evacuation Advisory'}
                  </span>
                </div>
                <p className="text-sm">{result.zone.name}</p>
                {result.zone.level === 'mandatory' && (
                  <p className="text-xs text-gray-400 mt-2">
                    You are in a mandatory evacuation zone. Please proceed to the nearest shelter immediately.
                  </p>
                )}
              </div>
            ) : (
              <div className="bg-success/10 border border-success/40 rounded-lg p-4">
                <p className="text-sm font-medium text-success">No evacuation zone at this address</p>
                <p className="text-xs text-gray-400 mt-1">Your location is not currently in an active evacuation zone.</p>
              </div>
            )}

            {result.nearest_shelter && (
              <div className="bg-panel rounded-lg border border-border p-4">
                <div className="flex items-center gap-2 mb-2">
                  <Home className="w-5 h-5 text-success" />
                  <span className="font-semibold">Nearest Shelter</span>
                </div>
                <p className="text-sm">{result.nearest_shelter.name}</p>
                <div className="flex items-center gap-4 mt-2 text-xs text-gray-400">
                  <span className="flex items-center gap-1">
                    <Navigation className="w-3 h-3" />
                    {result.nearest_shelter.distance_km} km away
                  </span>
                  <span>
                    Capacity: {result.nearest_shelter.occupancy}/{result.nearest_shelter.capacity}
                  </span>
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  )
}
