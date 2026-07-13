import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from nicegui import ui, app as nicegui_app

from config import settings
from api.routes import router, init_generator
from services.generator import MusicGenerator
from ui.page import build_page

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

generator = MusicGenerator()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await generator.start()
    yield
    await generator.stop()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    logger.error("Validation error on %s: %s", request.url.path, exc.errors())
    return JSONResponse(status_code=422, content={"detail": exc.errors()})


init_generator(generator)
app.include_router(router, prefix="/api")

# Serve generated audio files
import os
os.makedirs(settings.GENERATED_DIR, exist_ok=True)
app.mount("/generated", StaticFiles(directory=settings.GENERATED_DIR), name="generated")


# ── NiceGUI page ──────────────────────────────────────────────────────────────
@ui.page("/")
def index():
    build_page()


# Mount NiceGUI onto the FastAPI app (serves on same port)
ui.run_with(
    app,
    title="MusicForge",
    favicon="🎵",
    dark=True,
    storage_secret="musicforge-secret-2024",
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
