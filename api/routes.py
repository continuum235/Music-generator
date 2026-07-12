import json
import logging
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException

from models.schemas import (
    GenerateRequest,
    GenerateResponse,
    BatchGenerateRequest,
    BatchGenerateResponse,
    RemixRequest,
    JobStatus,
    JobUpdate,
    GenerationList,
    SettingsResponse,
    ModelInfo,
)
from services.generator import MusicGenerator, MODEL_MAP
from config import settings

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
        quantization=request.quantization.value,
    )

    return GenerateResponse(
        job_id=job_id,
        status=JobStatus.PENDING,
        message="Job submitted successfully",
    )


@router.post("/generate-batch", response_model=BatchGenerateResponse)
async def create_batch(request: BatchGenerateRequest):
    if generator is None:
        raise HTTPException(status_code=503, detail="Generator not initialized")

    if request.count > settings.MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"Batch size {request.count} exceeds maximum {settings.MAX_BATCH_SIZE}",
        )

    batch_id, job_ids = await generator.submit_batch(
        prompt=request.prompt,
        duration=request.duration,
        model_size=request.model_size.value,
        count=request.count,
        base_seed=request.base_seed,
        quantization=request.quantization.value,
    )

    return BatchGenerateResponse(
        batch_id=batch_id,
        job_ids=job_ids,
        status=JobStatus.PENDING,
        message=f"Batch of {request.count} jobs submitted",
    )


@router.post("/remix", response_model=GenerateResponse)
async def remix_generation(request: RemixRequest):
    if generator is None:
        raise HTTPException(status_code=503, detail="Generator not initialized")

    try:
        job_id = await generator.submit_remix(
            source_generation_id=request.source_generation_id,
            prompt=request.prompt,
            seed=request.seed,
            duration=request.duration,
            model_size=request.model_size.value if request.model_size else None,
            quantization=request.quantization.value,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return GenerateResponse(
        job_id=job_id,
        status=JobStatus.PENDING,
        message="Remix submitted successfully",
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


@router.get("/batches/{batch_id}")
async def get_batch_status(batch_id: str):
    if generator is None:
        raise HTTPException(status_code=503, detail="Generator not initialized")

    batch = generator.get_batch(batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch not found")

    return batch


@router.get("/settings", response_model=SettingsResponse)
async def get_settings():
    if generator is None:
        raise HTTPException(status_code=503, detail="Generator not initialized")

    models = generator.get_model_info()
    return SettingsResponse(
        models=[ModelInfo(**m) for m in models],
        device=generator._device,
        quantization=generator._quantization_mode,
        max_duration=settings.MAX_DURATION_SECONDS,
    )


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


@router.websocket("/ws/batch/{batch_id}")
async def websocket_batch_progress(websocket: WebSocket, batch_id: str):
    await websocket.accept()

    if generator is None:
        await websocket.send_json({"error": "Generator not initialized"})
        await websocket.close()
        return

    async def send_batch_update(batch_data: dict):
        try:
            await websocket.send_json(batch_data)
        except Exception:
            pass

    generator.register_batch_callback(batch_id, send_batch_update)

    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        pass
    finally:
        generator.unregister_batch_callback(batch_id)
