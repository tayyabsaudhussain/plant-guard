from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db, init_db
from app.core.logging import setup_logging
from app.models import Prediction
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


@app.get("/uploads/{name}", include_in_schema=False)
def uploaded_image(name: str, db: Session = Depends(get_db)) -> Response:
    """Serve a scan photo: from the disk cache if present, else from the database.

    Names are random UUIDs, so they work as unguessable links (an <img> tag
    cannot send the login token).
    """
    if "/" in name or "\\" in name or name.startswith("."):
        raise HTTPException(404)
    path = Path(settings.upload_dir) / name
    if path.is_file():
        return FileResponse(path)
    data = db.scalar(select(Prediction.image_data).where(Prediction.image_path == name))
    if not data:
        raise HTTPException(404)
    path.write_bytes(data)  # refill the cache
    return Response(data, media_type="image/jpeg",
                    headers={"Cache-Control": "public, max-age=604800"})


@app.get("/api/health", tags=["health"])
def health() -> dict:
    return {
        "status": "ok",
        "model_loaded": get_classifier().ready,
        "llm_model": settings.claude_model,
        "tracing": tracing.ENABLED,
    }
