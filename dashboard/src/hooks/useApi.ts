import { useState, useEffect, useCallback } from 'react'

export function useApi<T>(url: string, refreshMs = 15000) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const fetch_ = useCallback(async () => {
    try {
      const res = await fetch(url)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      setData(await res.json())
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }, [url])

  useEffect(() => {
    fetch_()
    const t = setInterval(fetch_, refreshMs)
    return () => clearInterval(t)
  }, [fetch_, refreshMs])

  return { data, error, loading, refetch: fetch_ }
}
