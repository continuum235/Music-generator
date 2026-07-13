"""Async helpers for talking to the FastAPI backend."""
import asyncio
import json
import httpx
import websockets


API_BASE = "http://localhost:8000/api"
WS_BASE = "ws://localhost:8000/api/ws"


async def fetch_generations():
    async with httpx.AsyncClient() as c:
        r = await c.get(f"{API_BASE}/generations")
        return r.json().get("generations", [])


async def fetch_settings():
    async with httpx.AsyncClient() as c:
        r = await c.get(f"{API_BASE}/settings")
        return r.json()


async def submit_generate(payload: dict) -> dict:
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(f"{API_BASE}/generate", json=payload)
        return r.json()


async def submit_batch(payload: dict) -> dict:
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(f"{API_BASE}/generate-batch", json=payload)
        return r.json()


async def submit_remix(payload: dict) -> dict:
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.post(f"{API_BASE}/remix", json=payload)
        return r.json()


async def watch_job(job_id: str, on_update):
    """Open WS for a job_id and call on_update(data) on each message."""
    uri = f"{WS_BASE}/{job_id}"
    try:
        async with websockets.connect(uri) as ws:
            async for raw in ws:
                data = json.loads(raw)
                await on_update(data)
                if data.get("status") in ("completed", "failed"):
                    break
    except Exception:
        pass
