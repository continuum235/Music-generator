import { useRef, useEffect, useState, useCallback } from 'react'

export default function ABComparison({ generations, onClose }) {
  const [selectedA, setSelectedA] = useState(null)
  const [selectedB, setSelectedB] = useState(null)
  const [playingA, setPlayingA] = useState(false)
  const [playingB, setPlayingB] = useState(false)
  const audioARef = useRef(null)
  const audioBRef = useRef(null)
  const canvasARef = useRef(null)
  const canvasBRef = useRef(null)
  const animRef = useRef(null)

  const drawWave = useCallback((canvas, audio, color, isPlaying) => {
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    const w = canvas.width
    const h = canvas.height
    ctx.clearRect(0, 0, w, h)
    ctx.fillStyle = '#12121a'
    ctx.fillRect(0, 0, w, h)

    const progress = audio && audio.duration ? audio.currentTime / audio.duration : 0
    const progressX = progress * w
    const barCount = 80
    const barW = w / barCount - 1

    for (let i = 0; i < barCount; i++) {
      const x = i * (barW + 1)
      const hash = Math.sin(i * 0.4 + (selectedA?.seed || 0)) * 0.5 + Math.cos(i * 0.6) * 0.3
      const env = Math.sin((i / barCount) * Math.PI) * 0.8 + 0.2
      const barH = (Math.abs(hash) * 0.6 + 0.2) * env * h * 0.7
      ctx.fillStyle = x < progressX ? color : '#2d2d44'
      ctx.fillRect(x, h / 2 - barH / 2, barW, barH)
    }
  }, [selectedA])

  useEffect(() => {
    if (selectedA && audioARef.current) {
      drawWave(canvasARef.current, audioARef.current, '#7c3aed', playingA)
    }
    if (selectedB && audioBRef.current) {
      drawWave(canvasBRef.current, audioBRef.current, '#3b82f6', playingB)
    }
  }, [selectedA, selectedB, playingA, playingB, drawWave])

  useEffect(() => {
    const animate = () => {
      if (selectedA && audioARef.current) drawWave(canvasARef.current, audioARef.current, '#7c3aed', playingA)
      if (selectedB && audioBRef.current) drawWave(canvasBRef.current, audioBRef.current, '#3b82f6', playingB)
      animRef.current = requestAnimationFrame(animate)
    }
    if (playingA || playingB) {
      animRef.current = requestAnimationFrame(animate)
    }
    return () => { if (animRef.current) cancelAnimationFrame(animRef.current) }
  }, [playingA, playingB, selectedA, selectedB, drawWave])

  const togglePlay = (side) => {
    const audio = side === 'A' ? audioARef.current : audioBRef.current
    const setPlaying = side === 'A' ? setPlayingA : setPlayingB
    if (!audio) return
    if (audio.paused) { audio.play(); setPlaying(true) }
    else { audio.pause(); setPlaying(false) }
  }

  const playBoth = () => {
    if (audioARef.current) { audioARef.current.currentTime = 0; audioARef.current.play(); setPlayingA(true) }
    if (audioBRef.current) { audioBRef.current.currentTime = 0; audioBRef.current.play(); setPlayingB(true) }
  }

  const stopBoth = () => {
    if (audioARef.current) { audioARef.current.pause(); audioARef.current.currentTime = 0 }
    if (audioBRef.current) { audioBRef.current.pause(); audioBRef.current.currentTime = 0 }
    setPlayingA(false)
    setPlayingB(false)
  }

  const fmt = (t) => {
    const m = Math.floor((t || 0) / 60)
    const s = Math.floor((t || 0) % 60)
    return `${m}:${s.toString().padStart(2, '0')}`
  }

  return (
    <div className="ab-comparison">
      <div className="ab-header">
        <h3>A/B Comparison</h3>
        <button className="close-btn" onClick={onClose}>✕</button>
      </div>

      <div className="ab-controls-bar">
        <button className="action-btn" onClick={playBoth}>Play Both</button>
        <button className="action-btn" onClick={stopBoth}>Stop</button>
      </div>

      <div className="ab-panels">
        <div className="ab-panel">
          <div className="ab-label">A</div>
          <select
            className="ab-select"
            value={selectedA?.id || ''}
            onChange={(e) => {
              const gen = generations.find((g) => g.id === e.target.value)
              setSelectedA(gen || null)
              stopBoth()
            }}
          >
            <option value="">Select track A...</option>
            {generations.map((g) => (
              <option key={g.id} value={g.id}>
                {g.prompt.slice(0, 40)} ({g.duration}s)
              </option>
            ))}
          </select>
          {selectedA && (
            <>
              <canvas ref={canvasARef} width={400} height={60} className="waveform-canvas ab-canvas" onClick={() => togglePlay('A')} />
              <div className="ab-player-row">
                <button className="play-btn small" onClick={() => togglePlay('A')}>
                  {playingA ? '⏸' : '▶'}
                </button>
                <span className="time-display">{fmt(audioARef.current?.currentTime)} / {fmt(audioARef.current?.duration)}</span>
              </div>
              <audio ref={audioARef} src={selectedA.audio_url} preload="auto" />
            </>
          )}
        </div>

        <div className="ab-vs">VS</div>

        <div className="ab-panel">
          <div className="ab-label b">B</div>
          <select
            className="ab-select"
            value={selectedB?.id || ''}
            onChange={(e) => {
              const gen = generations.find((g) => g.id === e.target.value)
              setSelectedB(gen || null)
              stopBoth()
            }}
          >
            <option value="">Select track B...</option>
            {generations.map((g) => (
              <option key={g.id} value={g.id}>
                {g.prompt.slice(0, 40)} ({g.duration}s)
              </option>
            ))}
          </select>
          {selectedB && (
            <>
              <canvas ref={canvasBRef} width={400} height={60} className="waveform-canvas ab-canvas" onClick={() => togglePlay('B')} />
              <div className="ab-player-row">
                <button className="play-btn small" onClick={() => togglePlay('B')}>
                  {playingB ? '⏸' : '▶'}
                </button>
                <span className="time-display">{fmt(audioBRef.current?.currentTime)} / {fmt(audioBRef.current?.duration)}</span>
              </div>
              <audio ref={audioBRef} src={selectedB.audio_url} preload="auto" />
            </>
          )}
        </div>
      </div>
    </div>
  )
}
