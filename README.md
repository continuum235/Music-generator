# MusicForge

Generate music from text prompts using Meta's MusicGen model.

## Architecture

```
User Prompt
    │
    ▼
FastAPI Backend (WebSocket progress)
    │
    ▼
MusicGen Transformer (text → audio tokens)
    │
    ▼
EnCodec Decoder (tokens → waveform)
    │
    ▼
WAV File → Audio Player
```

## Features

- Text-to-music generation using Meta's MusicGen
- Three model sizes: small, medium, large
- Batch generation (generate multiple variations at once)
- Remix existing generations with modified prompts or seeds
- Quantization support (4-bit and 8-bit via bitsandbytes)
- Configurable duration (1-30 seconds)
- Seed support for reproducible results
- Real-time progress via WebSockets (single jobs and batches)
- Generation history with audio playback
- A/B comparison for generated outputs
- Settings panel with model and device info

## Quick Start

```bash
pip install -r requirements.txt

# Start the backend
python main.py

# In another terminal, start the frontend
cd frontend
npm install
npm run dev
```

Access the app at http://localhost:5173

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/generate` | Submit a generation job |
| POST | `/api/generate-batch` | Submit a batch of generation jobs |
| POST | `/api/remix` | Remix an existing generation |
| GET | `/api/generations` | List all generations |
| GET | `/api/jobs/{job_id}` | Get job status |
| GET | `/api/batches/{batch_id}` | Get batch status |
| GET | `/api/settings` | Get model and device settings |
| WS | `/api/ws/{job_id}` | WebSocket for single job progress |
| WS | `/api/ws/batch/{batch_id}` | WebSocket for batch progress |

### Generate Request

```json
{
  "prompt": "Epic cinematic trailer music",
  "duration": 10,
  "model_size": "small",
  "seed": 42,
  "quantization": "none"
}
```

### Batch Generate Request

```json
{
  "prompt": "Upbeat electronic dance music",
  "duration": 15,
  "model_size": "small",
  "count": 4,
  "base_seed": 42,
  "quantization": "none"
}
```

### Remix Request

```json
{
  "source_generation_id": "<id>",
  "prompt": "Slower, more ambient version",
  "seed": 99,
  "quantization": "8bit"
}
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MODEL_CACHE_DIR` | `~/.cache/musicforge` | Where to cache model weights |
| `DEFAULT_MODEL` | `facebook/musicgen-small` | Default model |
| `MAX_DURATION_SECONDS` | `30` | Maximum generation length |
| `DEFAULT_QUANTIZATION` | `none` | Default quantization mode (`none`, `4bit`, `8bit`) |
| `MAX_BATCH_SIZE` | `16` | Maximum number of jobs in a batch |
| `LOG_LEVEL` | `INFO` | Logging level |

## Project Structure

```
musicforge/
├── main.py              # FastAPI application entry
├── config.py            # Settings and environment
├── api/
│   └── routes.py        # API routes and WebSocket
├── services/
│   └── generator.py     # MusicGen inference engine
├── models/
│   └── schemas.py       # Pydantic models
├── frontend/            # React + Vite frontend
│   └── src/
│       └── components/
│           ├── ABComparison.jsx
│           ├── AudioWorkspace.jsx
│           ├── GenerationCard.jsx
│           ├── GenerationQueue.jsx
│           ├── PromptComposer.jsx
│           └── SettingsPanel.jsx
└── generated/           # Output WAV files
```
