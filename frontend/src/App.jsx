import { useState, useEffect, useCallback } from 'react'

const API_BASE = '/api'
const WS_BASE = `ws://${window.location.host}/api/ws`

export default function App() {
  const [prompt, setPrompt] = useState('')
  const [duration, setDuration] = useState(10)
  const [modelSize, setModelSize] = useState('small')
  const [seed, setSeed] = useState('')
  const [generating, setGenerating] = useState(false)
  const [currentJob, setCurrentJob] = useState(null)
  const [generations, setGenerations] = useState([])

  const fetchGenerations = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/generations`)
      const data = await res.json()
      setGenerations(data.generations)
    } catch (err) {
      console.error('Failed to fetch generations:', err)
    }
  }, [])

  useEffect(() => {
    fetchGenerations()
  }, [fetchGenerations])

  const connectWebSocket = useCallback((jobId) => {
    const ws = new WebSocket(`${WS_BASE}/${jobId}`)

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      setCurrentJob(data)

      if (data.status === 'completed' || data.status === 'failed') {
        ws.close()
        setGenerating(false)
        fetchGenerations()
      }
    }

    ws.onerror = () => {
      setGenerating(false)
    }

    ws.onclose = () => {
      setGenerating(false)
    }

    return ws
  }, [fetchGenerations])

  const handleGenerate = async () => {
    if (!prompt.trim() || generating) return

    setGenerating(true)
    setCurrentJob(null)

    try {
      const res = await fetch(`${API_BASE}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt.trim(),
          duration,
          model_size: modelSize,
          seed: seed ? parseInt(seed) : null,
        }),
      })

      const data = await res.json()

      if (res.ok) {
        connectWebSocket(data.job_id)
      } else {
        setGenerating(false)
        alert(data.detail || 'Failed to submit generation')
      }
    } catch (err) {
      setGenerating(false)
      console.error('Generate error:', err)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleGenerate()
    }
  }

  return (
    <div className="app">
      <div className="header">
        <h1>MusicForge</h1>
        <p>Generate music from text prompts using Meta's MusicGen</p>
      </div>

      <div className="chat">
        <div className="input-area">
          <input
            type="text"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Describe the music you want to generate..."
            disabled={generating}
          />
          <button
            className="generate-btn"
            onClick={handleGenerate}
            disabled={generating || !prompt.trim()}
          >
            {generating ? 'Generating...' : 'Generate'}
          </button>
        </div>

        <div className="controls">
          <div className="control-group">
            <label>Duration</label>
            <select
              value={duration}
              onChange={(e) => setDuration(parseInt(e.target.value))}
              disabled={generating}
            >
              {[5, 10, 15, 20, 25, 30].map((s) => (
                <option key={s} value={s}>{s}s</option>
              ))}
            </select>
          </div>

          <div className="control-group">
            <label>Model</label>
            <select
              value={modelSize}
              onChange={(e) => setModelSize(e.target.value)}
              disabled={generating}
            >
              <option value="small">Small (Fast)</option>
              <option value="medium">Medium</option>
              <option value="large">Large (Best)</option>
            </select>
          </div>

          <div className="control-group">
            <label>Seed (optional)</label>
            <input
              type="number"
              value={seed}
              onChange={(e) => setSeed(e.target.value)}
              placeholder="Random"
              disabled={generating}
            />
          </div>
        </div>

        {currentJob && (
          <div className="generation-card">
            <div className="progress-bar">
              <div
                className="fill"
                style={{ width: `${currentJob.progress}%` }}
              />
            </div>
            <div className={`status-text ${currentJob.status === 'failed' ? 'error-text' : ''}`}>
              {currentJob.message}
              {currentJob.error && `: ${currentJob.error}`}
            </div>
          </div>
        )}
      </div>

      <div className="generations">
        {generations.length === 0 ? (
          <div className="empty-state">
            No generations yet. Enter a prompt above to create music.
          </div>
        ) : (
          generations.map((gen) => (
            <div key={gen.id} className="generation-card">
              <div className="prompt">{gen.prompt}</div>
              <div className="meta">
                {gen.duration}s • {gen.model_size}
                {gen.seed !== null && ` • seed: ${gen.seed}`}
              </div>
              <audio controls src={gen.audio_url} />
            </div>
          ))
        )}
      </div>
    </div>
  )
}
