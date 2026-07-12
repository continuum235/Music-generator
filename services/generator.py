import asyncio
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

QUANTIZATION_CONFIGS = {}


def _get_quantization_config(mode: str):
    if mode in QUANTIZATION_CONFIGS:
        return QUANTIZATION_CONFIGS[mode]

    config = None
    if mode == "4bit":
        try:
            import bitsandbytes as bnb
            from transformers import BitsAndBytesConfig
            config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
            )
            logger.info("4-bit quantization enabled via bitsandbytes")
        except ImportError:
            logger.warning("bitsandbytes not installed; falling back to full precision")
    elif mode == "8bit":
        try:
            from transformers import BitsAndBytesConfig
            config = BitsAndBytesConfig(
                load_in_8bit=True,
            )
            logger.info("8-bit quantization enabled via bitsandbytes")
        except ImportError:
            logger.warning("bitsandbytes not installed; falling back to full precision")

    QUANTIZATION_CONFIGS[mode] = config
    return config


class MusicGenerator:
    def __init__(self):
        self._models: dict[str, MusicgenForConditionalGeneration] = {}
        self._tokenizers: dict = {}
        self._jobs: dict[str, JobUpdate] = {}
        self._generations: list[Generation] = []
        self._batches: dict[str, dict] = {}
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        self._queue: asyncio.Queue = asyncio.Queue()
        self._worker_task: Optional[asyncio.Task] = None
        self._progress_callbacks: dict[str, list] = {}
        self._batch_callbacks: dict[str, list] = {}
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._quantization_mode: str = settings.DEFAULT_QUANTIZATION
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

    def _load_model(self, model_size: str, quantization: str = "none"):
        cache_key = f"{model_size}_{quantization}"
        if cache_key in self._models:
            return self._models[cache_key], self._tokenizers[cache_key]

        model_name = MODEL_MAP[model_size]
        logger.info(f"Loading model: {model_name} (quantization={quantization})")

        local_path = self._resolve_model_path(model_name)
        logger.info(f"Model path: {local_path}")

        quant_config = _get_quantization_config(quantization)
        kwargs = {"pretrained_model_name_or_path": local_path}
        if quant_config is not None:
            kwargs["quantization_config"] = quant_config

        model = MusicgenForConditionalGeneration.from_pretrained(**kwargs)
        model = model.to(self._device)
        model.eval()

        tokenizer = AutoTokenizer.from_pretrained(local_path)

        self._models[cache_key] = model
        self._tokenizers[cache_key] = tokenizer
        logger.info(f"Model {model_name} loaded (quantization={quantization})")
        return model, tokenizer

    def _generate_audio(
        self,
        prompt: str,
        duration: int,
        model_size: str,
        seed: Optional[int] = None,
        quantization: str = "none",
    ) -> tuple[np.ndarray, int]:
        model, tokenizer = self._load_model(model_size, quantization)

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
        quantization: str = "none",
        batch_id: Optional[str] = None,
    ) -> str:
        job_id = str(uuid.uuid4())
        self._jobs[job_id] = JobUpdate(
            job_id=job_id,
            status=JobStatus.PENDING,
            progress=0,
            message="Job queued",
            batch_id=batch_id,
        )
        await self._queue.put(
            {
                "job_id": job_id,
                "prompt": prompt,
                "duration": duration,
                "model_size": model_size,
                "seed": seed,
                "melody_path": melody_path,
                "quantization": quantization,
                "batch_id": batch_id,
            }
        )
        logger.info(f"Job {job_id} submitted (batch={batch_id})")
        return job_id

    async def submit_batch(
        self,
        prompt: str,
        duration: int = 10,
        model_size: str = "small",
        count: int = 4,
        base_seed: Optional[int] = None,
        quantization: str = "none",
    ) -> tuple[str, list[str]]:
        batch_id = str(uuid.uuid4())
        job_ids = []

        self._batches[batch_id] = {
            "batch_id": batch_id,
            "total": count,
            "completed": 0,
            "failed": 0,
            "job_ids": [],
        }

        for i in range(count):
            seed = (base_seed + i) if base_seed is not None else None
            job_id = await self.submit_job(
                prompt=prompt,
                duration=duration,
                model_size=model_size,
                seed=seed,
                quantization=quantization,
                batch_id=batch_id,
            )
            job_ids.append(job_id)
            self._batches[batch_id]["job_ids"].append(job_id)

        logger.info(f"Batch {batch_id} submitted with {count} jobs")
        return batch_id, job_ids

    async def submit_remix(
        self,
        source_generation_id: str,
        prompt: Optional[str] = None,
        seed: Optional[int] = None,
        duration: Optional[int] = None,
        model_size: Optional[str] = None,
        quantization: str = "none",
    ) -> str:
        source = None
        for g in self._generations:
            if g.id == source_generation_id:
                source = g
                break

        if source is None:
            raise ValueError(f"Source generation {source_generation_id} not found")

        return await self.submit_job(
            prompt=prompt if prompt is not None else source.prompt,
            duration=duration if duration is not None else source.duration,
            model_size=model_size if model_size is not None else source.model_size,
            seed=seed,
            quantization=quantization,
        )

    def get_job(self, job_id: str) -> Optional[JobUpdate]:
        return self._jobs.get(job_id)

    def get_batch(self, batch_id: str) -> Optional[dict]:
        return self._batches.get(batch_id)

    def get_generations(self) -> list[Generation]:
        return sorted(self._generations, key=lambda g: g.created_at, reverse=True)

    def get_model_info(self) -> list[dict]:
        infos = []
        for size, name in MODEL_MAP.items():
            loaded = any(k.startswith(f"{size}_") for k in self._models)
            quantized = "none"
            if loaded:
                for k in self._models:
                    if k.startswith(f"{size}_"):
                        quantized = k.split("_", 1)[1] if "_" in k else "none"
                        break
            infos.append({"size": size, "name": name, "loaded": loaded, "quantized": quantized})
        return infos

    def register_progress_callback(self, job_id: str, callback):
        if job_id not in self._progress_callbacks:
            self._progress_callbacks[job_id] = []
        self._progress_callbacks[job_id].append(callback)

    def unregister_progress_callback(self, job_id: str):
        self._progress_callbacks.pop(job_id, None)

    def register_batch_callback(self, batch_id: str, callback):
        if batch_id not in self._batch_callbacks:
            self._batch_callbacks[batch_id] = []
        self._batch_callbacks[batch_id].append(callback)

    def unregister_batch_callback(self, batch_id: str):
        self._batch_callbacks.pop(batch_id, None)

    async def _notify_progress(self, job_id: str, update: JobUpdate):
        self._jobs[job_id] = update
        callbacks = self._progress_callbacks.get(job_id, [])
        for callback in callbacks:
            try:
                await callback(update)
            except Exception as e:
                logger.error(f"Error sending progress update: {e}")

        batch_id = update.batch_id or (self._jobs[job_id].batch_id if job_id in self._jobs else None)
        if batch_id and batch_id in self._batches:
            batch = self._batches[batch_id]
            batch_callbacks = self._batch_callbacks.get(batch_id, [])
            for callback in batch_callbacks:
                try:
                    await callback(batch)
                except Exception as e:
                    logger.error(f"Error sending batch update: {e}")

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
                            batch_id=job.get("batch_id"),
                        ),
                    )

                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.PROCESSING,
                            progress=10,
                            message="Loading model and processing prompt...",
                            batch_id=job.get("batch_id"),
                        ),
                    )

                    audio_data, sample_rate = await self._loop.run_in_executor(
                        None,
                        self._generate_audio,
                        job["prompt"],
                        job["duration"],
                        job["model_size"],
                        job["seed"],
                        job.get("quantization", "none"),
                    )

                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.PROCESSING,
                            progress=80,
                            message="Saving audio file...",
                            batch_id=job.get("batch_id"),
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
                        batch_id=job.get("batch_id"),
                        quantization=job.get("quantization", "none"),
                    )
                    self._generations.append(generation)

                    if job.get("batch_id") and job["batch_id"] in self._batches:
                        self._batches[job["batch_id"]]["completed"] += 1

                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.COMPLETED,
                            progress=100,
                            message="Generation complete",
                            audio_url=audio_url,
                            batch_id=job.get("batch_id"),
                        ),
                    )
                    logger.info(f"Job {job_id} completed: {audio_url}")

                except Exception as e:
                    logger.error(f"Job {job_id} failed: {e}", exc_info=True)
                    if job.get("batch_id") and job["batch_id"] in self._batches:
                        self._batches[job["batch_id"]]["failed"] += 1

                    await self._notify_progress(
                        job_id,
                        JobUpdate(
                            job_id=job_id,
                            status=JobStatus.FAILED,
                            progress=0,
                            message="Generation failed",
                            error=str(e),
                            batch_id=job.get("batch_id"),
                        ),
                    )
                finally:
                    self._queue.task_done()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker error: {e}", exc_info=True)
