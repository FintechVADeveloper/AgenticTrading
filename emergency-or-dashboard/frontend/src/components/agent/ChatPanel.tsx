import { useState, useRef, useEffect } from 'react'
import { MessageSquare, Send, Mic, MicOff } from 'lucide-react'
import type { ChatMessage, MapHighlight } from '../../types'
import { apiPost } from '../../hooks/useApi'

interface ChatPanelProps {
  scenarioId?: string
  onHighlights: (highlights: MapHighlight[]) => void
}

export function ChatPanel({ scenarioId, onHighlights }: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: 'assistant', content: 'Ask me about evacuation zones, shelter capacity, assets, or system status.' },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [listening, setListening] = useState(false)
  const recognitionRef = useRef<SpeechRecognition | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text: string) => {
    if (!text.trim()) return
    setMessages((prev) => [...prev, { role: 'user', content: text }])
    setInput('')
    setLoading(true)

    try {
      const resp = await apiPost<{ reply: string; highlights: MapHighlight[] }>('/api/agent/chat', {
        message: text,
        scenario_id: scenarioId,
      })
      setMessages((prev) => [...prev, { role: 'assistant', content: resp.reply, highlights: resp.highlights }])
      if (resp.highlights?.length) onHighlights(resp.highlights)
    } catch {
      setMessages((prev) => [...prev, { role: 'assistant', content: 'Sorry, I encountered an error processing your request.' }])
    } finally {
      setLoading(false)
    }
  }

  const toggleVoice = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      alert('Speech recognition is not supported in this browser.')
      return
    }

    if (listening && recognitionRef.current) {
      recognitionRef.current.stop()
      setListening(false)
      return
    }

    const recognition = new SpeechRecognition()
    recognition.continuous = false
    recognition.interimResults = false
    recognition.lang = 'en-US'

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript
      setInput(transcript)
      sendMessage(transcript)
    }
    recognition.onend = () => setListening(false)
    recognition.onerror = () => setListening(false)

    recognitionRef.current = recognition
    recognition.start()
    setListening(true)
  }

  const speak = (text: string) => {
    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(text)
      utterance.rate = 1.0
      window.speechSynthesis.speak(utterance)
    }
  }

  return (
    <div className="bg-panel rounded-lg border border-border flex flex-col h-full">
      <div className="flex items-center gap-2 p-3 border-b border-border shrink-0">
        <MessageSquare className="w-4 h-4 text-accent" />
        <h3 className="text-sm font-semibold text-gray-300">Planning Assistant</h3>
      </div>

      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={`text-xs ${m.role === 'user' ? 'text-right' : ''}`}>
            <div className={`inline-block max-w-[90%] p-2 rounded-lg ${
              m.role === 'user' ? 'bg-accent/30 text-white' : 'bg-surface text-gray-300'
            }`}>
              <p className="whitespace-pre-wrap">{m.content}</p>
              {m.role === 'assistant' && (
                <button onClick={() => speak(m.content)} className="text-[10px] text-gray-500 mt-1 hover:text-accent">
                  🔊 Listen
                </button>
              )}
            </div>
          </div>
        ))}
        {loading && <p className="text-xs text-gray-500 animate-pulse">Thinking...</p>}
        <div ref={bottomRef} />
      </div>

      <div className="p-3 border-t border-border flex gap-2 shrink-0">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && sendMessage(input)}
          placeholder="Ask about zones, shelters, assets..."
          className="flex-1 bg-surface border border-border rounded px-3 py-2 text-xs"
        />
        <button onClick={toggleVoice} className={`p-2 rounded ${listening ? 'bg-danger/30 text-danger' : 'bg-border hover:bg-accent/20'}`}>
          {listening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
        </button>
        <button onClick={() => sendMessage(input)} disabled={loading}
          className="p-2 rounded bg-accent hover:bg-accent/80 disabled:opacity-50">
          <Send className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}

// Web Speech API types
interface SpeechRecognition extends EventTarget {
  continuous: boolean
  interimResults: boolean
  lang: string
  start(): void
  stop(): void
  onresult: ((event: SpeechRecognitionEvent) => void) | null
  onend: (() => void) | null
  onerror: (() => void) | null
}
interface SpeechRecognitionEvent { results: { [index: number]: { [index: number]: { transcript: string } } } }
declare global {
  interface Window {
    SpeechRecognition: new () => SpeechRecognition
    webkitSpeechRecognition: new () => SpeechRecognition
  }
}
