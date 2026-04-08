import { useCallback } from 'react'
import { useApi } from './useApi'
import type { AgentControl, ControlSettings } from '../types'

export function useControlApi() {
  const { data, refetch } = useApi<ControlSettings>('/api/control/settings', 10_000)

  const toggleAgent = useCallback(async (agent: string, enabled: boolean) => {
    const res = await fetch(`/api/control/agents/${agent}/toggle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    })
    if (!res.ok) throw new Error(`Toggle failed: HTTP ${res.status}`)
    await refetch()
    return res.json()
  }, [refetch])

  const saveAgentLimits = useCallback(async (agent: string, next: Partial<AgentControl>) => {
    const res = await fetch('/api/control/settings', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ agents: { [agent]: next } }),
    })
    if (!res.ok) throw new Error(`Update failed: HTTP ${res.status}`)
    await refetch()
    return res.json()
  }, [refetch])

  return { settings: data, saveAgentLimits, toggleAgent }
}
