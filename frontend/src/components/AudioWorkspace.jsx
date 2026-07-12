import { useRef, useEffect, useState, useCallback } from 'react'

export default function AudioWorkspace({ generation, onRemix }) {
  const audioRef = useRef(null)
  const canvasRef = useRef(null)
  const [playing, setPlaying] = useState(false)
  const [currentTime, setCurrentTime] = useState(0)
  const [duration, setDuration] = useState(0)
  const animationRef = useRef(null)

  const drawWaveform = useCallback(() => {
    const canvas = canvasRef.current
    const audio = audioRef.current
    if (!canvas || !audio) return

    const ctx = canvas.getContext('2d')
    const width = canvas.width
    const height = canvas.height

    ctx.clearRect(0, 0, width, height)

    const progress = duration > 0 ? currentTime / duration : 0
    const progressX = progress * width

    ctx.fillStyle = '#1a1a2e'
    ctx.fillRect(0, 0, width, height)

    const barCount = 60
    const barWidth = width / barCount - 1
    const centerY = height / 2

    for (let i = 0; i < barCount; i++) {
      const x = i * (barWidth + 1)
      const seed = generation.seed || 0
      const hash = Math.sin(i * 0.3 + seed) * 0.5 + Math.sin(i * 0.7 + seed * 2) * 0.3
      const normalizedI = i / barCount
      const envelope = Math.sin(normalizedI * Math.PI) * (1 - normalizedI * 0.3)
      const barHeight = (Math.abs(hash) * 0.7 + 0.15) * envelope * height * 0.8

      const isPast = x < progressX
      ctx.fillStyle = isPast ? '#7c3aed' : '#2d2d44'
      ctx.fillRect(x, centerY - barHeight / 2, barWidth, barHeight)
    }
  }, [currentTime, duration, generation.seed])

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
        drawWaveform()
        animationRef.current = requestAnimationFrame(animate)
      }
      animate()
    }

    const handlePause = () => {
      setPlaying(false)
      if (animationRef.current) cancelAnimationFrame(animationRef.current)
      drawWaveform()
    }

    const handleEnded = () => {
      setPlaying(false)
      setCurrentTime(0)
      if (animationRef.current) cancelAnimationFrame(animationRef.current)
      drawWaveform()
    }

    audio.addEventListener('timeupdate', updateTime)
    audio.addEventListener('play', handlePlay)
    audio.addEventListener('pause', handlePause)
    audio.addEventListener('ended', handleEnded)
    audio.addEventListener('loadedmetadata', updateTime)

    drawWaveform()

    return () => {
      audio.removeEventListener('timeupdate', updateTime)
      audio.removeEventListener('play', handlePlay)
      audio.removeEventListener('pause', handlePause)
      audio.removeEventListener('ended', handleEnded)
      audio.removeEventListener('loadedmetadata', updateTime)
      if (animationRef.current) cancelAnimationFrame(animationRef.current)
    }
  }, [generation.audio_url, drawWaveform])

  const togglePlay = () => {
    const audio = audioRef.current
    if (!audio) return
    if (playing) audio.pause()
    else audio.play()
  }

  const seekTo = (e) => {
    const canvas = canvasRef.current
    const audio = audioRef.current
    if (!canvas || !audio || !duration) return
    const rect = canvas.getBoundingClientRect()
    const x = e.clientX - rect.left
    const ratio = x / rect.width
    audio.currentTime = ratio * duration
  }

  const formatTime = (t) => {
    const m = Math.floor(t / 60)
    const s = Math.floor(t % 60)
    return `${m}:${s.toString().padStart(2, '0')}`
  }

  return (
    <div className="audio-workspace">
      <div className="workspace-header">
        <div className="prompt">{generation.prompt}</div>
        <div className="meta">
          {generation.duration}s • {generation.model_size}
          {generation.seed !== null && generation.seed !== undefined && ` • seed: ${generation.seed}`}
          {generation.quantization && generation.quantization !== 'none' && ` • ${generation.quantization}`}
        </div>
      </div>

      <canvas
        ref={canvasRef}
        width={800}
        height={80}
        className="waveform-canvas"
        onClick={seekTo}
      />

      <div className="audio-controls">
        <button className="play-btn" onClick={togglePlay}>
          {playing ? '⏸' : '▶'}
        </button>
        <span className="time-display">
          {formatTime(currentTime)} / {formatTime(duration)}
        </span>
        <audio ref={audioRef} src={generation.audio_url} preload="auto" />
      </div>

      <div className="workspace-actions">
        <button className="action-btn" onClick={() => onRemix(generation, 'seed')}>
          Remix (New Seed)
        </button>
        <button className="action-btn" onClick={() => onRemix(generation, 'prompt')}>
          Remix (Edit Prompt)
        </button>
      </div>
    </div>
  )
}
