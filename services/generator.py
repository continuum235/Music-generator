import asyncio
import json
import logging
import os
import uuid
from datetime import datetime
from typing import Optional

import numpy as np
import scipy.io.wavfile as wavfile
import torch
from transformers import (
    AutoTokenizer,
    MusicgenConfig,
    MusicgenForConditionalGeneration,
)

from config import settings
from models.schemas import JobStatus, JobUpdate, Generation

logger = logging.getLogger(__name__)

MusicgenForConditionalGeneration.config_class = MusicgenConfig

MODEL_MAP = {
    "small": "facebook/musicgen-small",
    "medium": "facebook/musicgen-medium",
    "large": "facebook/musicgen-large",
}


class MusicGenerator:
    def __init__(self):
        self._models: dict[str, MusicgenForConditionalGeneration] = {}
        self._tokenizers: dict = {}
        self._jobs: dict[str, JobUpdate] = {}
        self._generations: list[Generation] = []
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        self._queue: asyncio.Queue = asyncio.Queue()
        self._worker_task: Optional[asyncio.Task] = None
        self._progress_callbacks: dict[str, list] = {}
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        logger.info(f"MusicGenerator initialized on device: {self._device}")

    async def start(self):
        os.makedirs(settings.GENERATED_DIR, exist_ok=True)
        self._loop = asyncio.get_event_loop()
        self._worker_task = asyncio.create_task(self._worker())
        logger.info("Background worker started")

    async def stop(self):
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

    def _resolve_model_path(self, model_name: str) -> str:
        from huggingface_hub import snapshot_download
        return snapshot_download(model_name, cache_dir=settings.MODEL_CACHE_DIR)

    def _load_model(self, model_size: str):
        if model_size in self._models:
            return self._models[model_size], self._tokenizers[model_size]

        model_name = MODEL_MAP[model_size]
        logger.info(f"Loading model: {model_name}")

        local_path = self._resolve_model_path(model_name)
        logger.info(f"Model path: {local_path}")

        model = MusicgenForConditionalGeneration.from_pretrained(local_path)
        model = model.to(self._device)
        model.eval()

        tokenizer = AutoTokenizer.from_pretrained(local_path)

        self._models[model_size] = model
        self._tokenizers[model_size] = tokenizer
        logger.info(f"Model {model_name} loaded successfully")
        return model, tokenizer

    def _generate_audio(
        self,
        prompt: str,
        duration: int,
        model_size: str,
        seed: Optional[int] = None,
    ) -> tuple[np.ndarray, int]:
        model, tokenizer = self._load_model(model_size)

        if seed is not None:
            torch.manual_seed(seed)

        sampling_rate = model.config.audio_encoder.sampling_rate
        frame_rate = model.config.audio_encoder.frame_rate
        max_new_tokens = int(duration * frame_rate)
        max_position_embeddings = getattr(model.config.decoder, "max_position_embeddings", None)
        if max_position_embeddings is not None and max_new_tokens > max_position_embeddings:
            logger.warning(
                "Requested duration (%ss) requires %s tokens, capping to decoder max_position_embeddings=%s",
                duration,
                max_new_tokens,
                max_position_embeddings,
            )
            max_new_tokens = max_position_embeddings

        inputs = tokenizer(
            [prompt],
            padding=True,
            return_tensors="pt",
        ).to(self._device)

        logger.info(f"Generating {duration}s audio ({max_new_tokens} tokens)...")

        audio_values = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=(seed is None),
        )

        audio_data = audio_values[0].cpu().numpy()
        return audio_data, sampling_rate

    async def submit_job(
        self,
        prompt: str,
        duration: int = 10,
        model_size: str = "small",
        seed: Optional[int] = None,
        melody_path: Optional[str] = None,
    ) -> str:
        job_id = str(uuid.uuid4())
        self._jobs[job_id] = JobUpdate(
            job_id=job_id,
            status=JobStatus.PENDING,
            progress=0,
            message="Job queued",
        )
        await self._queue.put(
            {
                "job_id": job_id,
                "prompt": prompt,
                "duration": duration,
                "model_size": model_size,
                "seed": seed,
                "melody_path": melody_path,
            }
        )
        logger.info(f"Job {job_id} submitted")
        return job_id

    def get_job(self, job_id: str) -> Optional[JobUpdate]:
        return self._jobs.get(job_id)

    def get_generations(self) -> list[Generation]:
        return sorted(self._generations, key=lambda g: g.created_at, reverse=True)

    def register_progress_callback(self, job_id: str, callback):
        if job_id not in self._progress_callbacks:
            self._progress_callbacks[job_id] = []
        self._progress_callbacks[job_id].append(callback)

    def unregister_progress_callback(self, job_id: str):
        self._progress_callbacks.pop(job_id, None)

    async def _notify_progress(self, job_id: str, update: JobUpdate):
        self._jobs[job_id] = update
        callbacks = self._progress_callbacks.get(job_id, [])
        for callback in callbacks:
            try:
                await callback(update)
            except Exception as e:
                logger.error(f"Error sending progress update: {e}")

    async def _worker(self):
        while True:
            try:
                job = await self._queue.get()
                job_id = job["job_id"]

                try:
                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.PROCESSING,
                            progress=5,
                            message="Starting generation...",
                        ),
                    )

                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.PROCESSING,
                            progress=10,
                            message="Loading model and processing prompt...",
                        ),
                    )

                    audio_data, sample_rate = await self._loop.run_in_executor(
                        None,
                        self._generate_audio,
                        job["prompt"],
                        job["duration"],
                        job["model_size"],
                        job["seed"],
                    )

                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.PROCESSING,
                            progress=80,
                            message="Saving audio file...",
                        ),
                    )

                    filename = f"{job_id}.wav"
                    filepath = os.path.join(settings.GENERATED_DIR, filename)
                    wavfile.write(filepath, sample_rate, audio_data[0])

                    audio_url = f"/generated/{filename}"
                    generation = Generation(
                        id=job_id,
                        prompt=job["prompt"],
                        duration=job["duration"],
                        model_size=job["model_size"],
                        seed=job["seed"],
                        audio_url=audio_url,
                        created_at=datetime.now().isoformat(),
                    )
                    self._generations.append(generation)

                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.COMPLETED,
                            progress=100,
                            message="Generation complete",
                            audio_url=audio_url,
                        ),
                    )
                    logger.info(f"Job {job_id} completed: {audio_url}")

                except Exception as e:
                    logger.error(f"Job {job_id} failed: {e}", exc_info=True)
                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.FAILED,
                            progress=0,
                            message="Generation failed",
                            error=str(e),
                        ),
                    )
                finally:
                    self._queue.task_done()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker error: {e}", exc_info=True)
