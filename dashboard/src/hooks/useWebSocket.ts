import { useEffect, useRef, useState, useCallback } from 'react'
import type { WsEvent } from '../types'

type Handler = (event: WsEvent) => void

export function useWebSocket(url: string, onEvent: Handler) {
  const [connected, setConnected] = useState(false)
  const ws = useRef<WebSocket | null>(null)
  const retryTimer = useRef<ReturnType<typeof setTimeout>>()
  const handlerRef = useRef(onEvent)
  handlerRef.current = onEvent

  const connect = useCallback(() => {
    if (ws.current?.readyState === WebSocket.OPEN) return

    const socket = new WebSocket(url)
    ws.current = socket

    socket.onopen = () => setConnected(true)

    socket.onmessage = (e) => {
      try {
        const event: WsEvent = JSON.parse(e.data)
        handlerRef.current(event)
      } catch {
        // ignore malformed messages
      }
    }

    socket.onclose = () => {
      setConnected(false)
      retryTimer.current = setTimeout(connect, 3000)
    }

    socket.onerror = () => socket.close()
  }, [url])

  useEffect(() => {
    connect()
    return () => {
      clearTimeout(retryTimer.current)
      ws.current?.close()
    }
  }, [connect])

  return { connected }
}
