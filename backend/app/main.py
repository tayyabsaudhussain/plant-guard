from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.db import init_db
from app.core.logging import setup_logging
from app.routers import admin, auth, chat, diseases, predict
from app.services import tracing
from app.services.classifier import get_classifier

settings = get_settings()
setup_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield
    tracing.flush()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="AI-based plant disease detection: CNN classifier + RAG advice.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth.router, predict.router, chat.router, diseases.router, admin.router):
    app.include_router(r, prefix="/api")

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")


@app.get("/api/health", tags=["health"])
def health() -> dict:
    return {
        "status": "ok",
        "model_loaded": get_classifier().ready,
        "llm_model": settings.claude_model,
        "tracing": tracing.ENABLED,
    }
