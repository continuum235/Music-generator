from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class ModelSize(str, Enum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=500, description="Text prompt for music generation")
    duration: int = Field(default=10, ge=1, le=30, description="Duration in seconds")
    model_size: ModelSize = Field(default=ModelSize.SMALL, description="Model size: small, medium, or large")
    seed: Optional[int] = Field(default=None, description="Random seed for reproducibility")
    melody_path: Optional[str] = Field(default=None, description="Path to melody audio file for conditioning")


class GenerateResponse(BaseModel):
    job_id: str
    status: JobStatus
    message: str


class JobUpdate(BaseModel):
    job_id: str
    status: JobStatus
    progress: float = Field(ge=0, le=100, description="Progress percentage")
    message: str
    audio_url: Optional[str] = None
    error: Optional[str] = None


class Generation(BaseModel):
    id: str
    prompt: str
    duration: int
    model_size: str
    seed: Optional[int]
    audio_url: str
    created_at: str


class GenerationList(BaseModel):
    generations: list[Generation]
    total: int
