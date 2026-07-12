# MusicGPT

An open-source Python clone of MusicGPT that generates music from text prompts using Meta's MusicGen model.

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
- Configurable duration (1-30 seconds)
- Seed support for reproducible results
- Real-time progress via WebSockets
- Generation history with audio playback
- Docker support with optional CUDA

## Quick Start

### Local Development

```bash
# Install Python dependencies
pip install -r requirements.txt

# Start the backend
python main.py

# In another terminal, start the frontend
cd frontend
npm install
npm run dev
```

### Docker

```bash
docker-compose up --build
```

Access the app at http://localhost:8000 (Docker) or http://localhost:5173 (dev mode).

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/generate` | Submit a generation job |
| GET | `/api/generations` | List all generations |
| GET | `/api/jobs/{job_id}` | Get job status |
| WS | `/api/ws/{job_id}` | WebSocket for progress |

### Generate Request

```json
{
  "prompt": "Epic cinematic trailer music",
  "duration": 10,
  "model_size": "small",
  "seed": 42
}
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `MODEL_CACHE_DIR` | `~/.cache/musicgpt` | Where to cache model weights |
| `DEFAULT_MODEL` | `facebook/musicgen-small` | Default model |
| `MAX_DURATION_SECONDS` | `30` | Maximum generation length |
| `LOG_LEVEL` | `INFO` | Logging level |

## Project Structure

```
musicgpt-python/
├── main.py              # FastAPI application entry
├── config.py            # Settings and environment
├── api/
│   └── routes.py        # API routes and WebSocket
├── services/
│   └── generator.py     # MusicGen inference engine
├── models/
│   └── schemas.py       # Pydantic models
├── frontend/            # React + Vite frontend
├── generated/           # Output WAV files
├── Dockerfile           # CPU Docker build
├── Dockerfile.cuda      # GPU Docker build
└── docker-compose.yml   # Docker orchestration
```

## GPU Acceleration

For CUDA support, uncomment the `backend-gpu` service in `docker-compose.yml` and use the CUDA Dockerfile. Requires NVIDIA Container Toolkit.

## License

MIT
