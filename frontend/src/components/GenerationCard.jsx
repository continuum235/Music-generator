import { useRef, useEffect, useState } from 'react'

export default function GenerationCard({ generation, onRemix, onCompare, isSelected }) {
  const audioRef = useRef(null)
  const canvasRef = useRef(null)
  const [playing, setPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const animRef = useRef(null)

  useEffect(() => {
    const audio = audioRef.current
    if (!audio) return

    const updateTime = () => {
      setCurrentTime(audio.currentTime)
      setDuration(audio.duration || 0)
    }

    const handlePlay = () => {
      setPlaying(true)
      const animate = () => {
        updateTime()
        drawMiniWave()
        animRef.current = requestAnimationFrame(animate)
      }
      animate()
    }

    const handlePause = () => {
      setPlaying(false)
      if (animRef.current) cancelAnimationFrame(animRef.current)
    }

    const handleEnded = () => {
      setPlaying(false)
      setCurrentTime(0)
      if (animRef.current) cancelAnimationFrame(animRef.current)
      drawMiniWave()
    }

    audio.addEventListener('timeupdate', updateTime)
    audio.addEventListener('play', handlePlay)
    audio.addEventListener('pause', handlePause)
    audio.addEventListener('ended', handleEnded)
    audio.addEventListener('loadedmetadata', updateTime)

    drawMiniWave()

    return () => {
      audio.removeEventListener('timeupdate', updateTime)
      audio.removeEventListener('play', handlePlay)
      audio.removeEventListener('pause', handlePause)
      audio.removeEventListener('ended', handleEnded)
      audio.removeEventListener('loadedmetadata', updateTime)
      if (animRef.current) cancelAnimationFrame(animRef.current)
    }
  }, [generation.audio_url])

  const drawMiniWave = () => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    const w = canvas.width
    const h = canvas.height
    ctx.clearRect(0, 0, w, h)
    ctx.fillStyle = '#1a1a2e'
    ctx.fillRect(0, 0, w, h)

    const progress = duration > 0 ? currentTime / duration : 0
    const progressX = progress * w
    const barCount = 40
    const barW = w / barCount - 1

    for (let i = 0; i < barCount; i++) {
      const x = i * (barW + 1)
      const hash = Math.sin(i * 0.5 + (generation.seed || 0)) * 0.5 + Math.cos(i * 0.8) * 0.3
      const env = Math.sin((i / barCount) * Math.PI) * 0.7 + 0.3
      const barH = (Math.abs(hash) * 0.5 + 0.2) * env * h * 0.7
      ctx.fillStyle = x < progressX ? '#7c3aed' : '#2d2d44'
      ctx.fillRect(x, h / 2 - barH / 2, barW, barH)
    }
  }

  const togglePlay = (e) => {
    e.stopPropagation()
    const audio = audioRef.current
    if (!audio) return
    if (playing) audio.pause()
    else audio.play()
  }

  const fmt = (t) => {
    const m = Math.floor((t || 0) / 60)
    const s = Math.floor((t || 0) % 60)
    return `${m}:${s.toString().padStart(2, '0')}`
  }

  return (
    <div className={`generation-card ${isSelected ? 'selected' : ''}`}>
      <div className="card-top">
        <div className="prompt">{generation.prompt}</div>
        <div className="meta">
          {generation.duration}s • {generation.model_size}
          {generation.seed !== null && generation.seed !== undefined && ` • seed: ${generation.seed}`}
          {generation.quantization && generation.quantization !== 'none' && ` • ${generation.quantization}`}
        </div>
      </div>

      <canvas
        ref={canvasRef}
        width={400}
        height={48}
        className="waveform-canvas mini"
        onClick={togglePlay}
      />

      <div className="card-audio-row">
        <button className="play-btn tiny" onClick={togglePlay}>
          {playing ? '⏸' : '▶'}
        </button>
        <span className="time-display">{fmt(currentTime)} / {fmt(duration)}</span>
        <audio ref={audioRef} src={generation.audio_url} preload="auto" />
      </div>

      <div className="card-actions">
        <button className="action-btn small" onClick={() => onRemix(generation, 'seed')}>
          Remix
        </button>
        <button className="action-btn small" onClick={() => onRemix(generation, 'prompt')}>
          Edit
        </button>
        <button
          className={`action-btn small compare-btn ${isSelected ? 'active' : ''}`}
          onClick={() => onCompare(generation)}
        >
          {isSelected ? 'Deselect' : 'Compare'}
        </button>
      </div>
    </div>
  )
}
