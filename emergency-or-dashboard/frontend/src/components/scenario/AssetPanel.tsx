import { useState } from 'react'
import { Package, Plus, Trash2, Edit2 } from 'lucide-react'
import type { Asset } from '../../types'
import { apiPost, apiPut, apiDelete } from '../../hooks/useApi'

interface AssetPanelProps {
  assets: Asset[]
  onRefresh: () => void
  selectedId: string | null
  onSelect: (id: string | null) => void
  scenarioId?: string
}

const STATUS_COLORS: Record<string, string> = {
  available: 'text-success',
  deployed: 'text-warning',
  damaged: 'text-danger',
}

export function AssetPanel({ assets, onRefresh, selectedId, onSelect, scenarioId }: AssetPanelProps) {
  const [editing, setEditing] = useState<Asset | null>(null)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState({ name: '', type: 'supply', category: 'general', status: 'available', quantity: 1 })

  const qs = scenarioId ? `?scenario_id=${scenarioId}` : ''

  const handleCreate = async () => {
    await apiPost(`/api/assets${qs}`, form)
    setShowForm(false)
    setForm({ name: '', type: 'supply', category: 'general', status: 'available', quantity: 1 })
    onRefresh()
  }

  const handleUpdate = async () => {
    if (!editing) return
    await apiPut(`/api/assets/${editing.id}${qs}`, form)
    setEditing(null)
    onRefresh()
  }

  const handleDelete = async (id: string) => {
    await apiDelete(`/api/assets/${id}${qs}`)
    onSelect(null)
    onRefresh()
  }

  return (
    <div className="bg-panel rounded-lg border border-border p-3 space-y-2 flex flex-col h-full">
      <div className="flex items-center justify-between shrink-0">
        <div className="flex items-center gap-2 text-sm font-semibold text-gray-300">
          <Package className="w-4 h-4" />
          Asset Inventory
        </div>
        <button onClick={() => { setShowForm(true); setEditing(null) }} className="p-1 rounded hover:bg-border">
          <Plus className="w-4 h-4" />
        </button>
      </div>

      {(showForm || editing) && (
        <div className="space-y-2 p-2 bg-surface rounded border border-border shrink-0">
          <input
            placeholder="Asset name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            className="w-full bg-panel border border-border rounded px-2 py-1 text-xs"
          />
          <div className="grid grid-cols-2 gap-2">
            <select value={form.type} onChange={(e) => setForm({ ...form, type: e.target.value })}
              className="bg-panel border border-border rounded px-2 py-1 text-xs">
              <option value="supply">Supply</option>
              <option value="vehicle">Vehicle</option>
              <option value="equipment">Equipment</option>
            </select>
            <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}
              className="bg-panel border border-border rounded px-2 py-1 text-xs">
              <option value="available">Available</option>
              <option value="deployed">Deployed</option>
              <option value="damaged">Damaged</option>
            </select>
          </div>
          <input type="number" placeholder="Quantity" value={form.quantity}
            onChange={(e) => setForm({ ...form, quantity: parseInt(e.target.value) || 1 })}
            className="w-full bg-panel border border-border rounded px-2 py-1 text-xs" />
          <button
            onClick={editing ? handleUpdate : handleCreate}
            className="w-full py-1.5 bg-accent rounded text-xs font-medium hover:bg-accent/80"
          >
            {editing ? 'Update' : 'Create'} Asset
          </button>
        </div>
      )}

      <div className="overflow-y-auto flex-1 space-y-1">
        {assets.map((a) => (
          <div
            key={a.id}
            onClick={() => onSelect(a.id === selectedId ? null : a.id)}
            className={`flex items-center justify-between p-2 rounded text-xs cursor-pointer transition-colors ${
              a.id === selectedId ? 'bg-accent/20 border border-accent/40' : 'hover:bg-border/50 border border-transparent'
            }`}
          >
            <div>
              <p className="font-medium">{a.name}</p>
              <p className="text-gray-500">{a.type} · qty {a.quantity}</p>
            </div>
            <div className="flex items-center gap-1">
              <span className={STATUS_COLORS[a.status] || 'text-gray-400'}>{a.status}</span>
              <button onClick={(e) => {
                e.stopPropagation()
                setEditing(a)
                setForm({ name: a.name, type: a.type, category: a.category, status: a.status, quantity: a.quantity })
                setShowForm(false)
              }} className="p-0.5 hover:text-accent"><Edit2 className="w-3 h-3" /></button>
              <button onClick={(e) => { e.stopPropagation(); handleDelete(a.id) }}
                className="p-0.5 hover:text-danger"><Trash2 className="w-3 h-3" /></button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
