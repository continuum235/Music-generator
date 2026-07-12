import { useState, useEffect, useRef } from 'react'

const PRESETS = [
  { label: 'Upbeat Electronic', prompt: 'Upbeat electronic dance music with heavy bass, synthesizers, and a driving four-on-the-floor beat' },
  { label: 'Chill Lo-fi', prompt: 'Lo-fi hip hop beat with mellow piano chords, soft vinyl crackle, and relaxed drum patterns' },
  { label: 'Epic Orchestral', prompt: 'Epic cinematic orchestral score with dramatic strings, brass fanfares, and powerful percussion' },
  { label: 'Acoustic Folk', prompt: 'Warm acoustic folk song with fingerpicked guitar, gentle vocals melody, and soft harmonica' },
  { label: 'Jazz Lounge', prompt: 'Smooth jazz with walking bass, brushed drums, and mellow saxophone improvisation' },
  { label: 'Ambient Space', prompt: 'Ethereal ambient soundscape with evolving pads, deep drones, and cosmic reverberation' },
  { label: 'Rock Anthem', prompt: 'High-energy rock anthem with distorted electric guitars, pounding drums, and powerful vocals' },
  { label: 'Classical Piano', prompt: 'Beautiful classical piano solo with expressive dynamics and flowing arpeggios' },
]

const QUANT_OPTIONS = [
  { value: 'none', label: 'None (Full Precision)' },
  { value: '4bit', label: '4-bit (Low VRAM)' },
  { value: '8bit', label: '8-bit (Balanced)' },
]

export default function PromptComposer({
  prompt,
  setPrompt,
  duration,
  setDuration,
  modelSize,
  setModelSize,
  seed,
  setSeed,
  batchCount,
  setBatchCount,
  quantization,
  setQuantization,
  generating,
  onGenerate,
  onBatchGenerate,
}) {
  const [showPresets, setShowPresets] = useState(false)
  const [history, setHistory] = useState([])
  const [showHistory, setShowHistory] = useState(false)
  const [mode, setMode] = useState('single')
  const inputRef = useRef(null)

  useEffect(() => {
    const stored = localStorage.getItem('musicforge_prompt_history')
    if (stored) {
      try { setHistory(JSON.parse(stored)) } catch {}
    }
  }, [])

  const addToHistory = (p) => {
    const updated = [p, ...history.filter((h) => h !== p)].slice(0, 20)
    setHistory(updated)
    localStorage.setItem('musicforge_prompt_history', JSON.stringify(updated))
  }

  const handleSubmit = () => {
    if (!prompt.trim() || generating) return
    addToHistory(prompt.trim())
    if (mode === 'batch') {
      onBatchGenerate()
    } else {
      onGenerate()
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const selectPreset = (preset) => {
    setPrompt(preset.prompt)
    setShowPresets(false)
  }

  const selectHistory = (item) => {
    setPrompt(item)
    setShowHistory(false)
  }

  return (
    <div className="prompt-composer">
      <div className="mode-tabs">
        <button
          className={`mode-tab ${mode === 'single' ? 'active' : ''}`}
          onClick={() => setMode('single')}
        >
          Single
        </button>
        <button
          className={`mode-tab ${mode === 'batch' ? 'active' : ''}`}
          onClick={() => setMode('batch')}
        >
          Batch
        </button>
      </div>

      <div className="input-area">
        <div className="prompt-input-wrap">
          <input
            ref={inputRef}
            type="text"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={handleKeyDown}
            onFocus={() => { setShowHistory(false) }}
            placeholder="Describe the music you want to generate..."
            disabled={generating}
          />
          <div className="prompt-actions">
            <button
              className="icon-btn"
              onClick={() => { setShowPresets(!showPresets); setShowHistory(false) }}
              title="Presets"
            >
              ★
            </button>
            <button
              className="icon-btn"
              onClick={() => { setShowHistory(!showHistory); setShowPresets(false) }}
              title="History"
            >
              ⏱
            </button>
          </div>
        </div>

        {showPresets && (
          <div className="dropdown-menu">
            {PRESETS.map((p) => (
              <button key={p.label} className="dropdown-item" onClick={() => selectPreset(p)}>
                <span className="preset-label">{p.label}</span>
                <span className="preset-desc">{p.prompt.slice(0, 60)}...</span>
              </button>
            ))}
          </div>
        )}

        {showHistory && history.length > 0 && (
          <div className="dropdown-menu">
            {history.map((h, i) => (
              <button key={i} className="dropdown-item" onClick={() => selectHistory(h)}>
                {h}
              </button>
            ))}
          </div>
        )}

        <button
          className="generate-btn"
          onClick={handleSubmit}
          disabled={generating || !prompt.trim()}
        >
          {generating ? 'Generating...' : mode === 'batch' ? `Generate ${batchCount}x` : 'Generate'}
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
          <label>Quantization</label>
          <select
            value={quantization}
            onChange={(e) => setQuantization(e.target.value)}
            disabled={generating}
          >
            {QUANT_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>

        <div className="control-group">
          <label>Seed</label>
          <input
            type="number"
            value={seed}
            onChange={(e) => setSeed(e.target.value)}
            placeholder="Random"
            disabled={generating}
          />
        </div>

        {mode === 'batch' && (
          <div className="control-group">
            <label>Variations</label>
            <select
              value={batchCount}
              onChange={(e) => setBatchCount(parseInt(e.target.value))}
              disabled={generating}
            >
              {[2, 3, 4, 6, 8, 10, 16].map((n) => (
                <option key={n} value={n}>{n}x</option>
              ))}
            </select>
          </div>
        )}
      </div>
    </div>
  )
}
