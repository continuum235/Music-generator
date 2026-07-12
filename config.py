import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    APP_NAME: str = "MusicForge"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    MODEL_CACHE_DIR: str = os.path.expanduser("~/.cache/musicforge")
    DEFAULT_MODEL: str = "facebook/musicgen-small"
    MAX_DURATION_SECONDS: int = 30
    SAMPLE_RATE: int = 32000

    GENERATED_DIR: str = "generated"
    LOGS_DIR: str = "logs"
    LOG_LEVEL: str = "INFO"

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    DEFAULT_QUANTIZATION: str = "none"
    MAX_BATCH_SIZE: int = 16

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
