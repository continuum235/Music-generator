"""MusicForge global CSS theme for NiceGUI."""

THEME_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

:root {
  --bg-primary: #0a0a12;
  --bg-secondary: #12121e;
  --bg-card: #181828;
  --bg-glass: rgba(255,255,255,0.04);
  --bg-glass-hover: rgba(255,255,255,0.07);
  --border: rgba(255,255,255,0.08);
  --border-hover: rgba(124,58,237,0.5);
  --accent: #7c3aed;
  --accent-light: #a855f7;
  --accent-glow: rgba(124,58,237,0.3);
  --accent-b: #3b82f6;
  --text-primary: #f0f0f8;
  --text-secondary: #8888a8;
  --text-muted: #55556a;
  --success: #10b981;
  --warning: #f59e0b;
  --danger: #ef4444;
  --radius: 14px;
  --radius-sm: 8px;
  --shadow: 0 8px 32px rgba(0,0,0,0.5);
  --shadow-glow: 0 0 24px rgba(124,58,237,0.2);
  --transition: 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body, .q-page, html {
  background: var(--bg-primary) !important;
  font-family: 'Inter', system-ui, sans-serif !important;
  color: var(--text-primary) !important;
  min-height: 100vh;
}

/* ─── Scrollbar ─── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--bg-primary); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--accent); }

/* ─── Header ─── */
.mf-header {
  background: linear-gradient(135deg, #0d0d1a 0%, #1a0d2e 100%);
  border-bottom: 1px solid var(--border);
  padding: 20px 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  position: sticky;
  top: 0;
  z-index: 100;
  backdrop-filter: blur(20px);
}
.mf-logo {
  font-size: 28px;
  font-weight: 800;
  background: linear-gradient(135deg, #a855f7, #7c3aed, #3b82f6);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  letter-spacing: -0.5px;
}
.mf-tagline {
  font-size: 13px;
  color: var(--text-muted);
  margin-top: 2px;
}
.mf-header-btns { display: flex; gap: 10px; align-items: center; }

/* ─── Buttons ─── */
.mf-btn {
  background: var(--bg-glass);
  border: 1px solid var(--border);
  color: var(--text-primary);
  border-radius: var(--radius-sm);
  padding: 8px 18px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition);
  font-family: 'Inter', sans-serif;
}
.mf-btn:hover { background: var(--bg-glass-hover); border-color: var(--border-hover); }
.mf-btn.active { background: rgba(124,58,237,0.2); border-color: var(--accent); color: var(--accent-light); }

.mf-btn-primary {
  background: linear-gradient(135deg, var(--accent), #6d28d9);
  border: none;
  color: #fff;
  border-radius: var(--radius-sm);
  padding: 12px 32px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all var(--transition);
  box-shadow: 0 4px 20px var(--accent-glow);
  font-family: 'Inter', sans-serif;
  width: 100%;
}
.mf-btn-primary:hover { transform: translateY(-1px); box-shadow: 0 6px 28px var(--accent-glow); filter: brightness(1.1); }
.mf-btn-primary:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
.mf-btn-primary.loading { animation: pulse-glow 1.5s infinite; }

.mf-btn-sm {
  background: var(--bg-glass);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  border-radius: 6px;
  padding: 5px 12px;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition);
  font-family: 'Inter', sans-serif;
}
.mf-btn-sm:hover { border-color: var(--accent); color: var(--accent-light); }
.mf-btn-sm.compare-active { background: rgba(59,130,246,0.15); border-color: var(--accent-b); color: #93c5fd; }

/* ─── Layout ─── */
.mf-main { max-width: 1280px; margin: 0 auto; padding: 32px 40px; display: grid; grid-template-columns: 380px 1fr; gap: 28px; }
@media (max-width: 900px) { .mf-main { grid-template-columns: 1fr; padding: 20px; } }

/* ─── Card ─── */
.mf-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 24px;
  box-shadow: var(--shadow);
  transition: border-color var(--transition);
}
.mf-card:hover { border-color: rgba(124,58,237,0.2); }

/* ─── Composer ─── */
.mf-composer { display: flex; flex-direction: column; gap: 18px; }
.mf-section-title { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; color: var(--text-muted); margin-bottom: 8px; }

.mf-mode-tabs { display: flex; gap: 4px; background: var(--bg-secondary); border-radius: 8px; padding: 4px; }
.mf-mode-tab {
  flex: 1; padding: 8px; border: none; background: transparent; color: var(--text-muted);
  border-radius: 6px; font-size: 13px; font-weight: 500; cursor: pointer;
  transition: all var(--transition); font-family: 'Inter', sans-serif;
}
.mf-mode-tab.active { background: var(--bg-card); color: var(--text-primary); box-shadow: 0 2px 8px rgba(0,0,0,0.3); }

.mf-prompt-wrap { position: relative; }
.mf-prompt-input {
  width: 100%;
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-size: 14px;
  font-family: 'Inter', sans-serif;
  padding: 14px 50px 14px 16px;
  resize: vertical;
  min-height: 90px;
  transition: border-color var(--transition);
  outline: none;
}
.mf-prompt-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-glow); }

.mf-controls-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.mf-control label { font-size: 11px; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; display: block; margin-bottom: 6px; }
.mf-select, .mf-input {
  width: 100%; background: var(--bg-secondary); border: 1px solid var(--border);
  color: var(--text-primary); border-radius: var(--radius-sm); padding: 9px 12px;
  font-size: 13px; font-family: 'Inter', sans-serif; outline: none;
  transition: border-color var(--transition); appearance: none;
}
.mf-select:focus, .mf-input:focus { border-color: var(--accent); }

.mf-presets { display: flex; flex-direction: column; gap: 6px; max-height: 240px; overflow-y: auto; margin-top: 4px; }
.mf-preset-btn {
  background: var(--bg-secondary); border: 1px solid var(--border); color: var(--text-secondary);
  border-radius: 8px; padding: 10px 14px; text-align: left; cursor: pointer;
  transition: all var(--transition); font-family: 'Inter', sans-serif;
}
.mf-preset-btn:hover { border-color: var(--accent); background: var(--bg-glass-hover); color: var(--text-primary); }
.mf-preset-label { font-size: 13px; font-weight: 600; color: var(--accent-light); display: block; }
.mf-preset-desc { font-size: 11px; color: var(--text-muted); margin-top: 2px; display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* ─── Queue ─── */
.mf-queue { display: flex; flex-direction: column; gap: 10px; }
.mf-job-item {
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 14px 18px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  animation: slide-in 0.3s ease;
}
.mf-job-header { display: flex; justify-content: space-between; align-items: center; }
.mf-job-prompt { font-size: 13px; color: var(--text-primary); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 65%; }
.mf-job-status { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 1px; }
.mf-job-status.pending { color: var(--text-muted); }
.mf-job-status.processing { color: var(--warning); }
.mf-job-status.completed { color: var(--success); }
.mf-job-status.failed { color: var(--danger); }
.mf-progress-bar { height: 4px; background: var(--border); border-radius: 2px; overflow: hidden; }
.mf-progress-fill { height: 100%; border-radius: 2px; background: linear-gradient(90deg, var(--accent), var(--accent-light)); transition: width 0.4s ease; }
.mf-job-msg { font-size: 11px; color: var(--text-muted); }

/* ─── Generation Card ─── */
.mf-gen-card {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 20px;
  transition: all var(--transition);
  animation: fade-in 0.4s ease;
}
.mf-gen-card:hover { border-color: rgba(124,58,237,0.35); transform: translateY(-2px); box-shadow: var(--shadow-glow); }
.mf-gen-card.selected { border-color: var(--accent-b); background: rgba(59,130,246,0.06); }

.mf-gen-prompt { font-size: 14px; font-weight: 500; color: var(--text-primary); line-height: 1.5; margin-bottom: 6px; }
.mf-gen-meta { font-size: 11px; color: var(--text-muted); margin-bottom: 14px; display: flex; gap: 8px; flex-wrap: wrap; }
.mf-gen-meta span, .mf-gen-meta-tag { background: var(--bg-secondary); border-radius: 4px; padding: 2px 8px; font-size: 11px; color: var(--text-muted); }

.mf-waveform-wrap { background: #0d0d1a; border-radius: 8px; overflow: hidden; cursor: pointer; margin-bottom: 12px; }

.mf-audio-row { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.mf-play-btn {
  width: 36px; height: 36px; border-radius: 50%; background: linear-gradient(135deg, var(--accent), #6d28d9);
  border: none; color: #fff; font-size: 14px; cursor: pointer; display: flex; align-items: center; justify-content: center;
  transition: all var(--transition); box-shadow: 0 2px 10px var(--accent-glow); flex-shrink: 0;
}
.mf-play-btn:hover { transform: scale(1.08); }
.mf-time-display { font-size: 12px; color: var(--text-muted); font-variant-numeric: tabular-nums; }
.mf-audio-el { display: none; }

.mf-gen-actions { display: flex; gap: 8px; flex-wrap: wrap; }

/* ─── Sections ─── */
.mf-right-col { display: flex; flex-direction: column; gap: 24px; }
.mf-section-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.mf-section-label { font-size: 13px; font-weight: 700; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 1px; }
.mf-gen-count { font-size: 12px; color: var(--text-muted); }

.mf-empty-state {
  text-align: center; padding: 60px 20px; color: var(--text-muted);
  background: var(--bg-card); border: 1px dashed var(--border); border-radius: var(--radius);
}
.mf-empty-icon { font-size: 48px; margin-bottom: 16px; opacity: 0.3; }
.mf-empty-text { font-size: 14px; }

/* ─── Settings Panel ─── */
.mf-settings {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 24px;
  margin: 0 40px 24px;
}
.mf-settings-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 20px; }
.mf-setting-row { display: flex; flex-direction: column; gap: 4px; }
.mf-setting-label { font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; font-weight: 600; }
.mf-setting-val { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.mf-setting-val.cuda { color: #10b981; }

.mf-models-table { width: 100%; border-collapse: collapse; }
.mf-models-table th { font-size: 11px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; font-weight: 600; padding: 8px 12px; text-align: left; border-bottom: 1px solid var(--border); }
.mf-models-table td { padding: 12px 12px; font-size: 13px; border-bottom: 1px solid rgba(255,255,255,0.04); }
.mf-status-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--border); display: inline-block; margin-right: 8px; }
.mf-status-dot.loaded { background: var(--success); box-shadow: 0 0 6px rgba(16,185,129,0.5); }

/* ─── A/B Comparison ─── */
.mf-ab {
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 24px;
  margin: 0 40px 24px;
}
.mf-ab-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.mf-ab-panels { display: grid; grid-template-columns: 1fr auto 1fr; gap: 20px; align-items: start; }
.mf-ab-panel { display: flex; flex-direction: column; gap: 12px; }
.mf-ab-label { width: 40px; height: 40px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 18px; font-weight: 800; }
.mf-ab-label.a { background: rgba(124,58,237,0.2); color: var(--accent-light); }
.mf-ab-label.b { background: rgba(59,130,246,0.2); color: #93c5fd; }
.mf-ab-vs { font-size: 20px; font-weight: 800; color: var(--text-muted); align-self: center; padding-top: 50px; }
.mf-ab-controls { display: flex; gap: 10px; margin-bottom: 16px; }

/* ─── Quant info ─── */
.mf-quant-info { background: var(--bg-secondary); border-radius: 8px; padding: 16px; margin-top: 16px; }
.mf-quant-info h4 { font-size: 12px; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 10px; }
.mf-quant-info ul { list-style: none; display: flex; flex-direction: column; gap: 6px; }
.mf-quant-info li { font-size: 12px; color: var(--text-secondary); }
.mf-quant-info strong { color: var(--accent-light); }

/* ─── Divider ─── */
.mf-divider { height: 1px; background: var(--border); margin: 4px 0; }

/* ─── Close btn ─── */
.mf-close-btn { background: none; border: 1px solid var(--border); color: var(--text-muted); border-radius: 6px; width: 30px; height: 30px; cursor: pointer; font-size: 16px; display: flex; align-items: center; justify-content: center; transition: all var(--transition); }
.mf-close-btn:hover { border-color: var(--danger); color: var(--danger); }

/* ─── Nicegui overrides ─── */
.q-field__native, .q-field__input { color: var(--text-primary) !important; }
.q-notification { font-family: 'Inter', sans-serif !important; }

/* ─── Animations ─── */
@keyframes slide-in { from { opacity: 0; transform: translateY(-8px); } to { opacity: 1; transform: translateY(0); } }
@keyframes fade-in { from { opacity: 0; } to { opacity: 1; } }
@keyframes pulse-glow { 0%, 100% { box-shadow: 0 4px 20px var(--accent-glow); } 50% { box-shadow: 0 4px 40px rgba(124,58,237,0.6); } }
@keyframes spin { to { transform: rotate(360deg); } }

/* ─── Scrollable area ─── */
.mf-gen-list { display: flex; flex-direction: column; gap: 14px; }
.mf-gen-list:empty + .mf-empty-state { display: block; }
"""
