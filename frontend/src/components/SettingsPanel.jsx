import { useState, useEffect } from 'react'

const API_BASE = '/api'

export default function SettingsPanel({ quantization, setQuantization }) {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchSettings()
  }, [])

  const fetchSettings = async () => {
    try {
      const res = await fetch(`${API_BASE}/settings`)
      const data = await res.json()
      setSettings(data)
    } catch (err) {
      console.error('Failed to fetch settings:', err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) return <div className="settings-panel loading">Loading settings...</div>
  if (!settings) return <div className="settings-panel error">Failed to load settings</div>

  return (
    <div className="settings-panel">
      <h3 className="section-title">System Settings</h3>

      <div className="settings-grid">
        <div className="setting-item">
          <span className="setting-label">Device</span>
          <span className={`setting-value ${settings.device === 'cuda' ? 'cuda' : ''}`}>
            {settings.device.toUpperCase()}
          </span>
        </div>

        <div className="setting-item">
          <span className="setting-label">Max Duration</span>
          <span className="setting-value">{settings.max_duration}s</span>
        </div>

        <div className="setting-item">
          <span className="setting-label">Global Quantization</span>
          <select
            className="setting-select"
            value={quantization}
            onChange={(e) => setQuantization(e.target.value)}
          >
            <option value="none">None (Full Precision)</option>
            <option value="4bit">4-bit (Saves ~75% VRAM)</option>
            <option value="8bit">8-bit (Saves ~50% VRAM)</option>
          </select>
        </div>
      </div>

      <h3 className="section-title">Loaded Models</h3>
      <div className="models-list">
        {settings.models.map((m) => (
          <div key={m.size} className="model-item">
            <div className="model-info">
              <span className="model-name">{m.name}</span>
              <span className="model-size">{m.size}</span>
            </div>
            <div className="model-status">
              <span className={`status-dot ${m.loaded ? 'loaded' : ''}`} />
              <span>{m.loaded ? `Loaded (${m.quantized})` : 'Not loaded'}</span>
            </div>
          </div>
        ))}
      </div>

      <div className="quantization-info">
        <h4>Quantization Guide</h4>
        <ul>
          <li><strong>None:</strong> Full FP32 precision. Best quality, highest VRAM usage.</li>
          <li><strong>4-bit:</strong> NF4 quantization via bitsandbytes. ~75% VRAM reduction, minimal quality loss.</li>
          <li><strong>8-bit:</strong> INT8 quantization. ~50% VRAM reduction, slight quality impact.</li>
        </ul>
      </div>
    </div>
  )
}
