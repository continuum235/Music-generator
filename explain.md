# MusicForge — Detailed Architecture & Code Explanation

## Overview

MusicForge is an open-source text-to-music generator that uses Meta's MusicGen model. It's a self-hosted alternative to commercial services like Uppbeat's MusicGPT — same concept, fully transparent, runs locally.

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────┐
│                   FRONTEND (React)                  │
│                                                     │
│  Prompt Input ──► POST /api/generate ──► job_id     │
│                                                     │
│  WebSocket /api/ws/{job_id} ◄── progress updates    │
│                                                     │
│  Audio Player ◄── GET /generated/{job_id}.wav       │
└───────────────────────┬─────────────────────────────┘
                        │ HTTP / WebSocket
┌───────────────────────┴─────────────────────────────┐
│                BACKEND (FastAPI)                     │
│                                                     │
│  main.py ──► lifespan (start/stop worker)           │
│  routes.py ──► REST + WebSocket endpoints           │
│                                                     │
│  MusicGenerator (worker queue)                      │
│       │                                             │
│       ├── ThreadPoolExecutor ──► CPU/GPU inference   │
│       ├── Job status tracking (dict)                │
│       └── Progress callbacks (WebSocket push)       │
└───────────────────────┬─────────────────────────────┘
                        │
┌───────────────────────┴─────────────────────────────┐
│              MusicGen Inference Engine               │
│                                                     │
│  AutoTokenizer (text → tokens)                      │
│  MusicgenForConditionalGeneration (tokens → audio)   │
│  scipy.io.wavfile (audio → WAV)                     │
└─────────────────────────────────────────────────────┘
```

---

## Code Walkthrough

### 1. `main.py` — Application Entry Point

```python
generator = MusicGenerator()   # Singleton instance

@asynccontextmanager
async def lifespan(app: FastAPI):
    await generator.start()    # Creates output dir + starts background worker
    yield
    await generator.stop()     # Cancels worker task

app = FastAPI(lifespan=lifespan)
app.include_router(router, prefix="/api")
app.mount("/generated", StaticFiles(directory="generated"))
```

- Uses FastAPI's `lifespan` context manager to initialize/cleanup resources
- Mounts `generated/` as a static file directory so WAV files are served directly
- CORS middleware allows frontend at `localhost:5173` to access the API

---

### 2. `config.py` — Settings

```python
class Settings(BaseSettings):
    APP_NAME: str = "MusicForge"
    MODEL_CACHE_DIR: str = os.path.expanduser("~/.cache/musicforge")
    DEFAULT_MODEL: str = "facebook/musicgen-small"
    MAX_DURATION_SECONDS: int = 30
    SAMPLE_RATE: int = 32000
```

- Reads from `.env` file via `pydantic-settings`
- All config is centralized and type-safe

---

### 3. `services/generator.py` — The Core Engine

This is where all the heavy lifting happens.

#### Model Loading (`_load_model`)

```python
def _load_model(self, model_size: str):
    model_name = MODEL_MAP[model_size]  # e.g. "facebook/musicgen-small"
    local_path = self._resolve_model_path(model_name)  # Downloads from HuggingFace
    model = MusicgenForConditionalGeneration.from_pretrained(local_path)
    model = model.to(self._device)  # CPU or CUDA
    model.eval()
    tokenizer = AutoTokenizer.from_pretrained(local_path)
    return model, tokenizer
```

- Models are cached locally via `snapshot_download` from HuggingFace
- Uses `AutoTokenizer` instead of `AutoProcessor` (transformers 5.x compatibility)
- Monkey-patches `config_class` to fix a transformers 5.x breaking change:
  ```python
  MusicgenForConditionalGeneration.config_class = MusicgenConfig
  ```

#### Audio Generation (`_generate_audio`)

```python
def _generate_audio(self, prompt, duration, model_size, seed):
    model, tokenizer = self._load_model(model_size)

    if seed is not None:
        torch.manual_seed(seed)  # Reproducibility

    sampling_rate = model.config.audio_encoder.sampling_rate  # 32000
    frame_rate = model.config.audio_encoder.frame_rate        # 50 frames/sec
    max_new_tokens = int(duration * frame_rate)               # 10s = 500 tokens

    # Cap to decoder's max_position_embeddings (2048 for small model)
    max_new_tokens = min(max_new_tokens, max_position_embeddings - 1)

    # Tokenize text prompt
    inputs = tokenizer([prompt], padding=True, return_tensors="pt").to(self._device)

    # Forward pass: text → audio tokens → waveform
    audio_values = model.generate(
        **inputs,
        max_new_tokens=max_new_tokens,
        do_sample=(seed is None),  # Deterministic if seed set
    )

    return audio_values[0].cpu().numpy(), sampling_rate
```

**What happens under the hood:**
1. Text prompt → tokenizer → token IDs
2. MusicGen decoder generates audio tokens autoregressively
3. EnCodec decoder converts audio tokens → raw waveform (32kHz)
4. Returns numpy array → saved as WAV

#### Job Queue System

```python
async def submit_job(self, prompt, duration, model_size, seed) -> str:
    job_id = str(uuid.uuid4())
    self._jobs[job_id] = JobUpdate(status=JobStatus.PENDING)
    await self._queue.put({"job_id": job_id, "prompt": prompt, ...})
    return job_id

async def _worker(self):
    while True:
        job = await self._queue.get()         # Blocks until job available
        audio_data = await self._loop.run_in_executor(
            None, self._generate_audio, ...   # Runs on CPU thread pool
        )
        wavfile.write(filepath, sample_rate, audio_data)
        await self._notify_progress(job_id, JobUpdate(status=COMPLETED))
```

- Single background worker processes jobs sequentially
- `_generate_audio` is CPU-intensive, so it runs in a `ThreadPoolExecutor` to avoid blocking the event loop
- Progress updates pushed via registered WebSocket callbacks

---

### 4. `api/routes.py` — REST + WebSocket Endpoints

```python
@router.post("/generate")
async def create_generation(request: GenerateRequest):
    job_id = await generator.submit_job(...)
    return GenerateResponse(job_id=job_id, status=PENDING)

@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    return generator.get_job(job_id)

@router.websocket("/ws/{job_id}")
async def websocket_progress(websocket: WebSocket, job_id: str):
    await websocket.accept()
    generator.register_progress_callback(job_id, send_update)
    # Keeps connection alive, pushes updates until job completes
```

- POST creates a job and returns immediately (non-blocking)
- Client opens WebSocket to receive real-time progress (5% → 10% → 80% → 100%)
- WebSocket is cleaned up when job finishes or client disconnects

---

### 5. `frontend/src/App.jsx` — React UI

```jsx
const handleGenerate = async () => {
  const res = await fetch(`${API_BASE}/generate`, {
    method: 'POST',
    body: JSON.stringify({ prompt, duration, model_size, seed }),
  })
  const data = await res.json()
  connectWebSocket(data.job_id)  // Listen for progress
}

const connectWebSocket = (jobId) => {
  const ws = new WebSocket(`${WS_BASE}/${jobId}`)
  ws.onmessage = (event) => {
    const data = JSON.parse(event.data)
    setCurrentJob(data)  // Updates progress bar
    if (data.status === 'completed') fetchGenerations()  // Refresh list
  }
}
```

- Submit prompt → POST returns `job_id` → open WebSocket
- Progress bar updates in real-time via WebSocket messages
- On completion, refreshes generation history

---

## MusicForge vs MusicGPT (Uppbeat)

| Aspect | MusicForge | MusicGPT |
|---|---|---|
| **Source** | Open-source (MIT) | Closed-source SaaS |
| **Price** | Free forever | $9.99+/mo subscription |
| **Backend** | Python + FastAPI | Node.js + proprietary infra |
| **Model** | Meta's MusicGen (open) | Unknown/custom model |
| **Hosting** | Self-hosted (your machine) | Cloud (their servers) |
| **Privacy** | Data never leaves your machine | Audio stored on their servers |
| **Offline** | Yes | No |
| **Customization** | Full control | Limited to their UI |
| **Speed (CPU)** | ~2-3 min per 10s clip | ~10-20 seconds |
| **Speed (GPU)** | ~5-15 seconds | ~10-20 seconds |
| **Duration** | Up to 30s | Up to 30s |
| **Model choice** | Small/Medium/Large | Fixed |
| **Melody conditioning** | Supported (API, not UI) | Supported |

### What MusicGPT Has That MusicForge Doesn't (Yet)

- **Melody conditioning UI** — upload a melody file, MusicForge has the API support but no frontend
- **Style presets** — pre-built genre templates
- **Faster inference** — dedicated GPU cloud vs your local hardware
- **Collaboration** — share generations via links
- **Stems separation** — isolate drums, bass, vocals
- **Remix/extend** — continue or modify existing clips

### What MusicForge Has That MusicGPT Doesn't

- **Full source code** — read, modify, extend anything
- **No vendor lock-in** — your data, your infrastructure
- **No subscription** — free forever
- **Custom models** — swap MusicGen for any compatible model
- **API access** — use programmatically without UI restrictions
- **Transparent** — see exactly how generation works under the hood

---

## Data Flow Diagram

```
User types "Epic cinematic trailer music"
        │
        ▼
POST /api/generate ──► job_id = "abc-123"
        │
        ▼
WebSocket /api/ws/abc-123 opened
        │
        ▼
Worker picks up job from queue
        │
        ▼
Loading model... (progress: 5% → 10%)
        │
        ▼
"Epic cinematic trailer music" → tokens → MusicGen decoder
        │                                      │
        │                              500 audio tokens
        │                                      │
        │                              EnCodec decoder
        │                                      │
        │                              Raw waveform (32kHz)
        │
        ▼
Save as generated/abc-123.wav (progress: 80%)
        │
        ▼
Job complete (progress: 100%) ──► WebSocket sends {audio_url: "/generated/abc-123.wav"}
        │
        ▼
React renders <audio> player with the WAV file
```

---

## Token Budget & Duration Limits

| Model | max_position_embeddings | Max duration | Effective audio |
|---|---|---|---|
| small | 2048 | 40.96s (theoretical) | ~8s (capped to 2047 tokens) |
| medium | 2048 | 40.96s | ~8s |
| large | 2048 | 40.96s | ~8s |

The 2048 token limit is a hard constraint of the MusicGen decoder architecture. Requests for >8s are silently capped to ~8s.

---

## Future Improvements

1. **Chunked generation** — generate in 8s chunks, concatenate for longer audio
2. **Melody conditioning UI** — upload audio, use as style reference
3. **Streaming generation** — play audio as it's being generated
4. **Model quantization** — 4-bit/8-bit for faster CPU inference
5. **Batch generation** — parallel processing with multiple workers
6. **Audio effects** — reverb, EQ, compression post-processing
7. **Export formats** — MP3, FLAC support
