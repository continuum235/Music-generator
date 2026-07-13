"""MusicForge NiceGUI frontend — main page."""
import asyncio
import random
from nicegui import ui, app as nicegui_app

from ui.state import AppState, PRESETS, QUANT_OPTIONS, MODEL_OPTIONS, DURATION_OPTIONS, BATCH_OPTIONS
from ui.api_client import (
    fetch_generations, fetch_settings,
    submit_generate, submit_batch, submit_remix, watch_job,
)
from ui.theme import THEME_CSS

# ─── Waveform canvas JS ────────────────────────────────────────────────────────
WAVEFORM_JS = """
function drawWave(canvasId, seed, progress, color) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width, h = canvas.height;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = '#0d0d1a';
    ctx.fillRect(0, 0, w, h);
    const barCount = 48, barW = w / barCount - 1;
    const progressX = (progress || 0) * w;
    for (let i = 0; i < barCount; i++) {
        const x = i * (barW + 1);
        const hash = Math.sin(i * 0.5 + (seed || 0)) * 0.5 + Math.cos(i * 0.8) * 0.3;
        const env = Math.sin((i / barCount) * Math.PI) * 0.7 + 0.3;
        const barH = (Math.abs(hash) * 0.5 + 0.2) * env * h * 0.72;
        ctx.fillStyle = x < progressX ? color : '#2d2d44';
        ctx.fillRect(x, h / 2 - barH / 2, barW, barH);
    }
}
"""

# ─── Page builder ─────────────────────────────────────────────────────────────

def build_page():
    state = AppState()

    # Inject CSS + JS once
    ui.add_head_html(f"<style>{THEME_CSS}</style>")
    ui.add_head_html(f"<script>{WAVEFORM_JS}</script>")

    # ── Header ────────────────────────────────────────────────────────────────
    with ui.element("div").classes("mf-header"):
        with ui.element("div"):
            ui.label("MusicForge").classes("mf-logo")
            ui.label("Text-to-music powered by Meta's MusicGen").classes("mf-tagline")
        with ui.element("div").classes("mf-header-btns"):
            settings_btn = ui.button("⚙ Settings", on_click=lambda: toggle_settings()).classes("mf-btn")
            ab_btn = ui.button("⚖ A/B Compare", on_click=lambda: toggle_ab()).classes("mf-btn")

    # ── Settings panel (collapsible) ──────────────────────────────────────────
    settings_panel = ui.element("div").style("display:none").classes("mf-settings")
    with settings_panel:
        build_settings_panel(state)

    # ── A/B Comparison panel (collapsible) ────────────────────────────────────
    ab_panel = ui.element("div").style("display:none").classes("mf-ab")
    with ab_panel:
        build_ab_panel(state)

    # ── Main two-column layout ─────────────────────────────────────────────────
    with ui.element("div").classes("mf-main"):
        # LEFT: composer
        with ui.element("div"):
            composer_card = ui.element("div").classes("mf-card mf-composer")
            with composer_card:
                build_composer(state)

        # RIGHT: queue + generations
        right_col = ui.element("div").classes("mf-right-col")
        with right_col:
            # Active job queue
            queue_area = ui.element("div").classes("mf-card")
            with queue_area:
                with ui.element("div").classes("mf-section-header"):
                    ui.label("Active Jobs").classes("mf-section-label")
                job_list_el = ui.element("div").classes("mf-queue")

            # Generations list
            gen_area = ui.element("div").classes("mf-card")
            with gen_area:
                with ui.element("div").classes("mf-section-header"):
                    ui.label("Generations").classes("mf-section-label")
                gen_list_el = ui.element("div").classes("mf-gen-list")
                empty_el = ui.element("div").classes("mf-empty-state")
                with empty_el:
                    ui.label("🎵").classes("mf-empty-icon")
                    ui.label("No generations yet. Enter a prompt to create music.").classes("mf-empty-text")

    # ── Toggle helpers ─────────────────────────────────────────────────────────
    def toggle_settings():
        state.show_settings = not state.show_settings
        settings_panel.style("display: block" if state.show_settings else "display: none")
        settings_btn.classes(add="active" if state.show_settings else "", remove="" if state.show_settings else "active")

    def toggle_ab():
        state.show_ab = not state.show_ab
        ab_panel.style("display: block" if state.show_ab else "display: none")
        ab_btn.classes(add="active" if state.show_ab else "", remove="" if state.show_ab else "active")
        # Repopulate dropdowns with latest generations each time panel opens
        if state.show_ab and hasattr(state, "_refresh_ab"):
            state._refresh_ab()

    # ── Job tracking ──────────────────────────────────────────────────────────
    job_ui_map: dict = {}  # job_id -> {progress_el, status_el, msg_el}

    def add_job_card(job_id: str, prompt: str):
        with job_list_el:
            with ui.element("div").classes("mf-job-item") as card:
                with ui.element("div").classes("mf-job-header"):
                    ui.label(prompt[:60]).classes("mf-job-prompt")
                    status_el = ui.label("pending").classes("mf-job-status pending")
                bar_wrap = ui.element("div").classes("mf-progress-bar")
                with bar_wrap:
                    fill_el = ui.element("div").classes("mf-progress-fill").style("width:0%")
                msg_el = ui.label("Queued…").classes("mf-job-msg")
        job_ui_map[job_id] = {"card": card, "status": status_el, "fill": fill_el, "msg": msg_el}

    async def on_job_update(job_id: str, data: dict):
        ui_refs = job_ui_map.get(job_id)
        if not ui_refs:
            return
        status = data.get("status", "pending")
        progress = data.get("progress", 0)
        message = data.get("message", "")
        ui_refs["fill"].style(f"width:{progress}%")
        ui_refs["status"].text = status
        ui_refs["status"].classes(remove="pending processing completed failed", add=status)
        ui_refs["msg"].text = message

        if status in ("completed", "failed"):
            state.generating = False
            await asyncio.sleep(2)
            ui_refs["card"].delete()
            job_ui_map.pop(job_id, None)
            await refresh_generations()

    async def watch_and_update(job_id: str):
        async def handler(data):
            await on_job_update(job_id, data)
        await watch_job(job_id, handler)

    # ── Generate ──────────────────────────────────────────────────────────────
    async def do_generate():
        if not state.prompt.strip() or state.generating:
            return
        state.generating = True

        seed_val = int(state.seed) if state.seed.strip().isdigit() else None
        payload = {
            "prompt": state.prompt.strip(),
            "duration": state.duration,
            "model_size": state.model_size,
            "seed": seed_val,
            "quantization": state.quantization,
        }

        if state.mode == "batch":
            data = await submit_batch({**payload, "count": state.batch_count})
            if "batch_id" in data:
                for jid in data.get("job_ids", []):
                    add_job_card(jid, state.prompt)
                    asyncio.ensure_future(watch_and_update(jid))
            else:
                ui.notify(data.get("detail", "Batch failed"), type="negative")
                state.generating = False
        else:
            data = await submit_generate(payload)
            if "job_id" in data:
                add_job_card(data["job_id"], state.prompt)
                asyncio.ensure_future(watch_and_update(data["job_id"]))
            else:
                ui.notify(data.get("detail", "Generation failed"), type="negative")
                state.generating = False

    async def do_remix(generation: dict):
        state.generating = True
        seed_val = random.randint(0, 999999)
        data = await submit_remix({
            "source_generation_id": generation["id"],
            "seed": seed_val,
        })
        if "job_id" in data:
            add_job_card(data["job_id"], generation["prompt"])
            asyncio.ensure_future(watch_and_update(data["job_id"]))
        else:
            ui.notify(data.get("detail", "Remix failed"), type="negative")
            state.generating = False

    # ── Generations refresh ───────────────────────────────────────────────────
    async def refresh_generations():
        gens = await fetch_generations()
        state.generations = gens
        gen_list_el.clear()
        if gens:
            empty_el.style("display:none")
            with gen_list_el:
                for gen in gens:
                    build_generation_card(gen, do_remix, state)
        else:
            empty_el.style("display:block")

    # ── Initial load ──────────────────────────────────────────────────────────
    ui.timer(0, refresh_generations, once=True)

    # ── Wire generate button ──────────────────────────────────────────────────
    # Stored in state so composer can access it
    state._do_generate = do_generate
    return state


# ─── Composer ─────────────────────────────────────────────────────────────────

def build_composer(state: AppState):
    ui.label("Compose").classes("mf-section-title")

    # Mode tabs
    with ui.element("div").classes("mf-mode-tabs"):
        single_tab = ui.button("Single", on_click=lambda: set_mode("single")).classes("mf-mode-tab active")
        batch_tab = ui.button("Batch", on_click=lambda: set_mode("batch")).classes("mf-mode-tab")

    def set_mode(m: str):
        state.mode = m
        single_tab.classes(add="active" if m == "single" else "", remove="" if m == "single" else "active")
        batch_tab.classes(add="active" if m == "batch" else "", remove="" if m == "batch" else "active")
        batch_row.style("display: flex" if m == "batch" else "display: none")

    # Prompt textarea
    prompt_input = ui.textarea(placeholder="Describe the music you want to generate…") \
        .classes("mf-prompt-input").style("width:100%")
    prompt_input.bind_value(state, "prompt")

    # Presets toggle
    show_presets_el = ui.element("div").style("display:none")
    with show_presets_el:
        ui.label("Presets").classes("mf-section-title")
        with ui.element("div").classes("mf-presets"):
            for p in PRESETS:
                def _pick(preset=p):
                    state.prompt = preset["prompt"]
                    prompt_input.set_value(preset["prompt"])
                    show_presets_el.style("display:none")
                btn = ui.element("div").classes("mf-preset-btn")
                with btn:
                    ui.label(p["label"]).classes("mf-preset-label")
                    ui.label(p["prompt"][:70] + "…").classes("mf-preset-desc")
                btn.on("click", _pick)

    def toggle_presets():
        state.show_presets = not state.show_presets
        show_presets_el.style("display:block" if state.show_presets else "display:none")

    ui.button("★ Presets", on_click=toggle_presets).classes("mf-btn").style("width:100%;margin-top:4px")

    # Controls grid
    with ui.element("div").classes("mf-controls-grid"):
        with ui.element("div").classes("mf-control"):
            ui.element("label").text = "Duration"
            dur_sel = ui.select(
                {str(d): f"{d}s" for d in DURATION_OPTIONS},
                value=str(state.duration),
                on_change=lambda e: setattr(state, "duration", int(e.value))
            ).classes("mf-select")

        with ui.element("div").classes("mf-control"):
            ui.element("label").text = "Model"
            ui.select(
                {k: v for k, v in MODEL_OPTIONS},
                value=state.model_size,
                on_change=lambda e: setattr(state, "model_size", e.value)
            ).classes("mf-select")

        with ui.element("div").classes("mf-control"):
            ui.element("label").text = "Quantization"
            ui.select(
                {k: v for k, v in QUANT_OPTIONS},
                value=state.quantization,
                on_change=lambda e: setattr(state, "quantization", e.value)
            ).classes("mf-select")

        with ui.element("div").classes("mf-control"):
            ui.element("label").text = "Seed (optional)"
            ui.input(placeholder="Random").classes("mf-input") \
                .bind_value(state, "seed")

    # Batch count row (hidden in single mode)
    batch_row = ui.element("div").classes("mf-control").style("display:none")
    with batch_row:
        ui.element("label").text = "Variations"
        ui.select(
            {str(n): f"{n}x" for n in BATCH_OPTIONS},
            value=str(state.batch_count),
            on_change=lambda e: setattr(state, "batch_count", int(e.value))
        ).classes("mf-select")

    # Generate button
    async def _gen():
        if hasattr(state, "_do_generate"):
            await state._do_generate()

    gen_btn = ui.button("Generate", on_click=_gen).classes("mf-btn-primary")


# ─── Generation card ──────────────────────────────────────────────────────────

def build_generation_card(gen: dict, on_remix, state: AppState):
    is_sel = state.compare_a and state.compare_a.get("id") == gen["id"] or \
             state.compare_b and state.compare_b.get("id") == gen["id"]

    card_cls = "mf-gen-card selected" if is_sel else "mf-gen-card"
    canvas_id = f"wave_{gen['id'].replace('-','')}"

    with ui.element("div").classes(card_cls):
        ui.label(gen["prompt"]).classes("mf-gen-prompt")
        with ui.element("div").classes("mf-gen-meta"):
            ui.label(f"{gen['duration']}s").classes("mf-gen-meta-tag")
            ui.label(gen["model_size"]).classes("mf-gen-meta-tag")
            if gen.get("seed") is not None:
                ui.label(f"seed {gen['seed']}").classes("mf-gen-meta-tag")
            if gen.get("quantization") and gen["quantization"] != "none":
                ui.label(gen["quantization"]).classes("mf-gen-meta-tag")

        # Waveform canvas
        with ui.element("div").classes("mf-waveform-wrap"):
            ui.html(f'<canvas id="{canvas_id}" width="600" height="56" style="width:100%;height:56px;display:block;cursor:pointer"></canvas>')

        # Audio element + controls
        audio_id = f"audio_{gen['id'].replace('-','')}"
        ui.html(f'<audio id="{audio_id}" src="{gen["audio_url"]}" preload="auto" class="mf-audio-el"></audio>')

        with ui.element("div").classes("mf-audio-row"):
            play_btn = ui.button("▶", on_click=None).classes("mf-play-btn")
            ui.label("0:00 / 0:00").classes("mf-time-display")

        # Wire play button via JS
        play_js = f"""
        (function(){{
            var a = document.getElementById('{audio_id}');
            var btn = document.querySelector('[data-play="{audio_id}"]');
            if(!a) return;
            a.addEventListener('play', function(){{ }});
            if(a.paused) {{ a.play(); }} else {{ a.pause(); }}
            a.ontimeupdate = function(){{
                var cur = Math.floor(a.currentTime), dur = Math.floor(a.duration||0);
                var fmt = function(t){{ return Math.floor(t/60)+':'+('0'+Math.floor(t%60)).slice(-2); }};
            }};
        }})();
        """
        play_btn.on("click", lambda: ui.run_javascript(f"""
            (function(){{
                var a = document.getElementById('{audio_id}');
                if(!a) return;
                if(a.paused) a.play(); else a.pause();
            }})();
        """))

        # Draw waveform after render
        seed_val = gen.get("seed") or 0
        ui.run_javascript(f"setTimeout(function(){{drawWave('{canvas_id}', {seed_val}, 0, '#7c3aed');}}, 100);")

        with ui.element("div").classes("mf-gen-actions"):
            ui.button("Remix", on_click=lambda g=gen: asyncio.ensure_future(on_remix(g))).classes("mf-btn-sm")
            _url = gen["audio_url"]
            ui.button("⬇ Download", on_click=lambda u=_url: ui.run_javascript(
                f"window.open('{u}','_blank')"
            )).classes("mf-btn-sm")


# ─── Settings panel ────────────────────────────────────────────────────────────

def build_settings_panel(state: AppState):
    ui.label("System Settings").classes("mf-section-title")
    info_area = ui.element("div")

    async def load():
        try:
            s = await fetch_settings()
            info_area.clear()
            with info_area:
                with ui.element("div").classes("mf-settings-grid"):
                    with ui.element("div").classes("mf-setting-row"):
                        ui.element("div").classes("mf-setting-label").text = "Device"
                        cls = "mf-setting-val cuda" if s.get("device") == "cuda" else "mf-setting-val"
                        ui.element("div").classes(cls).text = s.get("device", "cpu").upper()
                    with ui.element("div").classes("mf-setting-row"):
                        ui.element("div").classes("mf-setting-label").text = "Max Duration"
                        ui.element("div").classes("mf-setting-val").text = f"{s.get('max_duration',30)}s"
                    with ui.element("div").classes("mf-setting-row"):
                        ui.element("div").classes("mf-setting-label").text = "Quantization"
                        ui.element("div").classes("mf-setting-val").text = s.get("quantization","none")

                ui.element("div").classes("mf-section-title").style("margin-top:16px").text = "Loaded Models"
                ui.html("""<table class="mf-models-table">
                    <thead><tr><th>Model</th><th>Size</th><th>Status</th></tr></thead>
                    <tbody>""" +
                    "".join(
                        f"<tr><td>{m['name']}</td><td>{m['size']}</td><td>"
                        f"<span class='mf-status-dot {'loaded' if m['loaded'] else ''}'></span>"
                        f"{'Loaded (' + m['quantized'] + ')' if m['loaded'] else 'Not loaded'}</td></tr>"
                        for m in s.get("models", [])
                    ) + "</tbody></table>")

                with ui.element("div").classes("mf-quant-info"):
                    ui.element("h4").text = "Quantization Guide"
                    ui.html("""<ul class='mf-quant-info'>
                        <li><strong>None:</strong> Full FP32 — best quality, highest VRAM</li>
                        <li><strong>4-bit:</strong> NF4 via bitsandbytes — ~75% VRAM savings</li>
                        <li><strong>8-bit:</strong> INT8 — ~50% VRAM savings, slight quality drop</li>
                    </ul>""")
        except Exception as e:
            info_area.clear()
            with info_area:
                ui.element("div").text = f"Could not load settings: {e}"

    ui.timer(0, load, once=True)


# ─── A/B Comparison panel ──────────────────────────────────────────────

def build_ab_panel(state: AppState):
    with ui.element("div").classes("mf-ab-header"):
        ui.label("A/B Comparison").classes("mf-section-label")
        ui.label("Select two tracks to compare side-by-side.").classes("mf-tagline")

    with ui.element("div").classes("mf-ab-controls"):
        ui.button("▶ Play Both", on_click=lambda: ui.run_javascript("""
            ['ab_audio_a','ab_audio_b'].forEach(function(id){
                var a=document.getElementById(id); if(a){a.currentTime=0;a.play();}
            });
        """)).classes("mf-btn")
        ui.button("⏹ Stop Both", on_click=lambda: ui.run_javascript("""
            ['ab_audio_a','ab_audio_b'].forEach(function(id){
                var a=document.getElementById(id); if(a){a.pause();a.currentTime=0;}
            });
        """)).classes("mf-btn")

    def _gen_options():
        opts = {"": "Select track…"}
        for g in state.generations:
            lbl = g["prompt"][:40] + ("…" if len(g["prompt"]) > 40 else "")
            lbl += f"  [{g['duration']}s · seed {g.get('seed', '?') }]"
            opts[g["audio_url"]] = lbl
        return opts

    def _seed_for(url: str) -> int:
        for g in state.generations:
            if g["audio_url"] == url:
                return g.get("seed") or 0
        return 0

    with ui.element("div").classes("mf-ab-panels"):
        # Panel A
        with ui.element("div").classes("mf-ab-panel"):
            ui.label("A").classes("mf-ab-label a")

            def update_a(e):
                url = e.value or ""
                if url:
                    seed = _seed_for(url)
                    ui.run_javascript(
                        f"(function(){{"
                        f"var a=document.getElementById('ab_audio_a');"
                        f"if(a){{a.src='{url}';a.load();}}"
                        f"drawWave('ab_wave_a',{seed},0,'#7c3aed');"
                        f"}})();"
                    )

            sel_a = ui.select(_gen_options(), value="", label="Track A", on_change=update_a).classes("mf-select")
            ui.html('<canvas id="ab_wave_a" width="500" height="60" style="width:100%;height:60px;display:block;border-radius:8px"></canvas>')
            ui.html('<audio id="ab_audio_a" preload="auto"></audio>')
            ui.button("▶ Play A", on_click=lambda: ui.run_javascript(
                "var a=document.getElementById('ab_audio_a');if(a){if(a.paused)a.play();else a.pause();}"
            )).classes("mf-btn")

        ui.label("VS").classes("mf-ab-vs")

        # Panel B
        with ui.element("div").classes("mf-ab-panel"):
            ui.label("B").classes("mf-ab-label b")

            def update_b(e):
                url = e.value or ""
                if url:
                    seed = _seed_for(url)
                    ui.run_javascript(
                        f"(function(){{"
                        f"var a=document.getElementById('ab_audio_b');"
                        f"if(a){{a.src='{url}';a.load();}}"
                        f"drawWave('ab_wave_b',{seed},0,'#3b82f6');"
                        f"}})();"
                    )

            sel_b = ui.select(_gen_options(), value="", label="Track B", on_change=update_b).classes("mf-select")
            ui.html('<canvas id="ab_wave_b" width="500" height="60" style="width:100%;height:60px;display:block;border-radius:8px"></canvas>')
            ui.html('<audio id="ab_audio_b" preload="auto"></audio>')
            ui.button("▶ Play B", on_click=lambda: ui.run_javascript(
                "var a=document.getElementById('ab_audio_b');if(a){if(a.paused)a.play();else a.pause();}"
            )).classes("mf-btn")

    # Expose refresh so toggle_ab can repopulate dropdowns after new generations
    def refresh_ab_options():
        opts = _gen_options()
        sel_a.set_options(opts, value=sel_a.value or "")
        sel_b.set_options(opts, value=sel_b.value or "")

    state._refresh_ab = refresh_ab_options
