import { useState, useEffect, useCallback } from 'react'
import PromptComposer from './components/PromptComposer'
import GenerationQueue from './components/GenerationQueue'
import AudioWorkspace from './components/AudioWorkspace'
import GenerationCard from './components/GenerationCard'
import ABComparison from './components/ABComparison'
import SettingsPanel from './components/SettingsPanel'

const API_BASE = '/api'
const WS_BASE = `ws://${window.location.host}/api/ws`

export default function App() {
  const [prompt, setPrompt] = useState('')
  const [duration, setDuration] = useState(10)
  const [modelSize, setModelSize] = useState('small')
  const [seed, setSeed] = useState('')
  const [batchCount, setBatchCount] = useState(4)
  const [quantization, setQuantization] = useState('none')
  const [generating, setGenerating] = useState(false)
  const [activeJobs, setActiveJobs] = useState([])
  const [generations, setGenerations] = useState([])
  const [workspace, setWorkspace] = useState(null)
  const [showComparison, setShowComparison] = useState(false)
  const [compareSelections, setCompareSelections] = useState([])
  const [showSettings, setShowSettings] = useState(false)
  const [activeBatchCount, setActiveBatchCount] = useState(0)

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

      setActiveJobs((prev) => {
        const exists = prev.find((j) => j.job_id === data.job_id)
        if (exists) {
          return prev.map((j) => (j.job_id === data.job_id ? { ...j, ...data } : j))
        }
        return [...prev, data]
      })

      if (data.status === 'completed' || data.status === 'failed') {
        setTimeout(() => {
          setActiveJobs((prev) => prev.filter((j) => j.job_id !== data.job_id))
        }, 2000)
        fetchGenerations()
        setGenerating(false)
      }
    }

    ws.onerror = () => setGenerating(false)
    ws.onclose = () => {}

    return ws
  }, [fetchGenerations])

  const handleGenerate = async () => {
    if (!prompt.trim() || generating) return

    setGenerating(true)

    try {
      const res = await fetch(`${API_BASE}/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt.trim(),
          duration,
          model_size: modelSize,
          seed: seed ? parseInt(seed) : null,
          quantization,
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

  const handleBatchGenerate = async () => {
    if (!prompt.trim() || generating) return

    setGenerating(true)

    try {
      const res = await fetch(`${API_BASE}/generate-batch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: prompt.trim(),
          duration,
          model_size: modelSize,
          count: batchCount,
          base_seed: seed ? parseInt(seed) : null,
          quantization,
        }),
      })

      const data = await res.json()

      if (res.ok) {
        setActiveBatchCount(data.job_ids.length)
        data.job_ids.forEach((jobId) => connectWebSocket(jobId))
      } else {
        setGenerating(false)
        alert(data.detail || 'Failed to submit batch')
      }
    } catch (err) {
      setGenerating(false)
      console.error('Batch generate error:', err)
    }
  }

  const handleRemix = (generation, type) => {
    if (type === 'prompt') {
      setPrompt(generation.prompt + ' (remix)')
    } else {
      setSeed(String(Math.floor(Math.random() * 999999)))
    }
    setDuration(generation.duration)
    setModelSize(generation.model_size)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleRemixSubmit = async (generation, newSeed) => {
    setGenerating(true)
    try {
      const res = await fetch(`${API_BASE}/remix`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          source_generation_id: generation.id,
          seed: newSeed,
        }),
      })
      const data = await res.json()
      if (res.ok) {
        connectWebSocket(data.job_id)
      } else {
        setGenerating(false)
        alert(data.detail || 'Remix failed')
      }
    } catch (err) {
      setGenerating(false)
      console.error('Remix error:', err)
    }
  }

  const handleCompare = (generation) => {
    setCompareSelections((prev) => {
      const exists = prev.find((g) => g.id === generation.id)
      if (exists) return prev.filter((g) => g.id !== generation.id)
      if (prev.length >= 2) return [prev[1], generation]
      return [...prev, generation]
    })
  }

  const handleOpenWorkspace = (generation) => {
    setWorkspace(generation)
  }

  return (
    <div className="app">
      <div className="header">
        <h1>MusicForge</h1>
        <p>Generate music from text prompts using Meta's MusicGen</p>
        <div className="header-actions">
          <button
            className={`header-btn ${showSettings ? 'active' : ''}`}
            onClick={() => setShowSettings(!showSettings)}
          >
            Settings
          </button>
          <button
            className={`header-btn ${showComparison ? 'active' : ''}`}
            onClick={() => setShowComparison(!showComparison)}
            disabled={compareSelections.length < 2}
          >
            A/B Compare {compareSelections.length > 0 && `(${compareSelections.length})`}
          </button>
        </div>
      </div>

      {showSettings && (
        <SettingsPanel quantization={quantization} setQuantization={setQuantization} />
      )}

      {showComparison && (
        <ABComparison
          generations={generations}
          onClose={() => setShowComparison(false)}
        />
      )}

      <div className="main-content">
        <div className="composer-section">
          <PromptComposer
            prompt={prompt}
            setPrompt={setPrompt}
            duration={duration}
            setDuration={setDuration}
            modelSize={modelSize}
            setModelSize={setModelSize}
            seed={seed}
            setSeed={setSeed}
            batchCount={batchCount}
            setBatchCount={setBatchCount}
            quantization={quantization}
            setQuantization={setQuantization}
            generating={generating}
            onGenerate={handleGenerate}
            onBatchGenerate={handleBatchGenerate}
          />
        </div>

        <GenerationQueue jobs={activeJobs} />

        {workspace && (
          <div className="workspace-section">
            <div className="section-header">
              <h3 className="section-title">Workspace</h3>
              <button className="close-btn" onClick={() => setWorkspace(null)}>✕</button>
            </div>
            <AudioWorkspace generation={workspace} onRemix={handleRemix} />
          </div>
        )}

        <div className="generations">
          <div className="section-header">
            <h3 className="section-title">Generations ({generations.length})</h3>
            {compareSelections.length === 2 && (
              <button
                className="action-btn"
                onClick={() => setShowComparison(true)}
              >
                Open A/B Comparison
              </button>
            )}
          </div>

          {generations.length === 0 ? (
            <div className="empty-state">
              No generations yet. Enter a prompt above to create music.
            </div>
          ) : (
            generations.map((gen) => (
              <GenerationCard
                key={gen.id}
                generation={gen}
                onRemix={handleRemix}
                onCompare={handleCompare}
                isSelected={compareSelections.some((g) => g.id === gen.id)}
              />
            ))
          )}
        </div>
      </div>
    </div>
  )
}
