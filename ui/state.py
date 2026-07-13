"""Shared app state for MusicForge NiceGUI UI."""
from dataclasses import dataclass, field
from typing import Optional

PRESETS = [
    {"label": "Upbeat Electronic", "prompt": "Upbeat electronic dance music with heavy bass, synthesizers, and a driving four-on-the-floor beat"},
    {"label": "Chill Lo-fi", "prompt": "Lo-fi hip hop beat with mellow piano chords, soft vinyl crackle, and relaxed drum patterns"},
    {"label": "Epic Orchestral", "prompt": "Epic cinematic orchestral score with dramatic strings, brass fanfares, and powerful percussion"},
    {"label": "Acoustic Folk", "prompt": "Warm acoustic folk song with fingerpicked guitar, gentle vocals melody, and soft harmonica"},
    {"label": "Jazz Lounge", "prompt": "Smooth jazz with walking bass, brushed drums, and mellow saxophone improvisation"},
    {"label": "Ambient Space", "prompt": "Ethereal ambient soundscape with evolving pads, deep drones, and cosmic reverberation"},
    {"label": "Rock Anthem", "prompt": "High-energy rock anthem with distorted electric guitars, pounding drums, and powerful vocals"},
    {"label": "Classical Piano", "prompt": "Beautiful classical piano solo with expressive dynamics and flowing arpeggios"},
]

QUANT_OPTIONS = [
    ("none", "None (Full Precision)"),
    ("4bit", "4-bit (Low VRAM)"),
    ("8bit", "8-bit (Balanced)"),
]

MODEL_OPTIONS = [
    ("small", "Small (Fast)"),
    ("medium", "Medium"),
    ("large", "Large (Best)"),
]

DURATION_OPTIONS = [5, 10, 15, 20, 25, 30]
BATCH_OPTIONS = [2, 3, 4, 6, 8, 10, 16]


@dataclass
class AppState:
    prompt: str = ""
    duration: int = 10
    model_size: str = "small"
    seed: str = ""
    batch_count: int = 4
    quantization: str = "none"
    mode: str = "single"   # "single" | "batch"
    generating: bool = False
    show_settings: bool = False
    show_ab: bool = False
    show_presets: bool = False
    active_jobs: dict = field(default_factory=dict)   # job_id -> job data
    generations: list = field(default_factory=list)
    compare_a: Optional[dict] = None
    compare_b: Optional[dict] = None
