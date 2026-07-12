from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class ModelSize(str, Enum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class QuantizationMode(str, Enum):
    NONE = "none"
    BIT4 = "4bit"
    BIT8 = "8bit"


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
    quantization: QuantizationMode = Field(default=QuantizationMode.NONE, description="Model quantization mode")


class BatchGenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=500, description="Text prompt for music generation")
    duration: int = Field(default=10, ge=1, le=30, description="Duration in seconds")
    model_size: ModelSize = Field(default=ModelSize.SMALL, description="Model size: small, medium, or large")
    count: int = Field(default=4, ge=1, le=16, description="Number of variations to generate")
    base_seed: Optional[int] = Field(default=None, description="Base seed; variations use base_seed + i offset")
    quantization: QuantizationMode = Field(default=QuantizationMode.NONE, description="Model quantization mode")


class RemixRequest(BaseModel):
    source_generation_id: str = Field(..., description="ID of the generation to remix")
    prompt: Optional[str] = Field(default=None, max_length=500, description="Modified prompt (keeps original if null)")
    seed: Optional[int] = Field(default=None, description="New seed (random if null)")
    duration: Optional[int] = Field(default=None, ge=1, le=30, description="New duration (keeps original if null)")
    model_size: Optional[ModelSize] = Field(default=None, description="New model size (keeps original if null)")
    quantization: QuantizationMode = Field(default=QuantizationMode.NONE, description="Model quantization mode")


class GenerateResponse(BaseModel):
    job_id: str
    status: JobStatus
    message: str


class BatchGenerateResponse(BaseModel):
    batch_id: str
    job_ids: list[str]
    status: JobStatus
    message: str


class JobUpdate(BaseModel):
    job_id: str
    status: JobStatus
    progress: float = Field(ge=0, le=100, description="Progress percentage")
    message: str
    audio_url: Optional[str] = None
    error: Optional[str] = None
    batch_id: Optional[str] = None


class BatchUpdate(BaseModel):
    batch_id: str
    total: int
    completed: int
    failed: int
    job_ids: list[str]


class Generation(BaseModel):
    id: str
    prompt: str
    duration: int
    model_size: str
    seed: Optional[int]
    audio_url: str
    created_at: str
    batch_id: Optional[str] = None
    quantization: str = "none"


class GenerationList(BaseModel):
    generations: list[Generation]
    total: int


class ModelInfo(BaseModel):
    size: str
    name: str
    loaded: bool
    quantized: str


class SettingsResponse(BaseModel):
    models: list[ModelInfo]
    device: str
    quantization: str
    max_duration: int
