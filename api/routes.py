import json
import logging
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException

from models.schemas import GenerateRequest, GenerateResponse, JobStatus, JobUpdate, GenerationList
from services.generator import MusicGenerator

logger = logging.getLogger(__name__)
router = APIRouter()

generator: Optional[MusicGenerator] = None


def init_generator(gen: MusicGenerator):
    global generator
    generator = gen


@router.post("/generate", response_model=GenerateResponse)
async def create_generation(request: GenerateRequest):
    if generator is None:
        raise HTTPException(status_code=503, detail="Generator not initialized")

    job_id = await generator.submit_job(
        prompt=request.prompt,
        duration=request.duration,
        model_size=request.model_size.value,
        seed=request.seed,
        melody_path=request.melody_path,
    )

    return GenerateResponse(
        job_id=job_id,
        status=JobStatus.PENDING,
        message="Job submitted successfully",
    )


@router.get("/generations", response_model=GenerationList)
async def list_generations():
    if generator is None:
        raise HTTPException(status_code=503, detail="Generator not initialized")

    generations = generator.get_generations()
    return GenerationList(generations=generations, total=len(generations))


@router.get("/jobs/{job_id}", response_model=JobUpdate)
async def get_job_status(job_id: str):
    if generator is None:
        raise HTTPException(status_code=503, detail="Generator not initialized")

    job = generator.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    return job


@router.websocket("/ws/{job_id}")
async def websocket_progress(websocket: WebSocket, job_id: str):
    await websocket.accept()

    if generator is None:
        await websocket.send_json({"error": "Generator not initialized"})
        await websocket.close()
        return

    async def send_update(update: JobUpdate):
        try:
            await websocket.send_json(update.model_dump())
        except Exception:
            pass

    generator.register_progress_callback(job_id, send_update)

    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        generator.unregister_progress_callback(job_id)
