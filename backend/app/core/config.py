"""App settings, read from environment variables or backend/.env."""

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]

# Load .env into os.environ so the Anthropic and Langfuse SDKs see their keys too.
load_dotenv(BACKEND_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    app_name: str = "Plant Guard API"
    environment: str = "development"

    # Database: SQLite for quick local runs, PostgreSQL + pgvector in production.
    database_url: str = f"sqlite:///{BACKEND_DIR / 'plantguard.db'}"

    # Auth
    jwt_secret: str = "dev-only-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    cors_origins: str = "http://localhost:5173"

    # Classifier
    model_path: str = str(BACKEND_DIR / "models" / "plant_guard.onnx")
    labels_path: str = str(BACKEND_DIR / "models" / "labels.json")
    image_size: int = 224
    confidence_threshold: float = 0.60
    leaf_check: bool = True

    # Uploads
    max_upload_mb: int = 5
    upload_dir: str = str(BACKEND_DIR / "uploads")

    # RAG
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_dim: int = 384
    embedding_cache_dir: str | None = None  # set in Docker so the model is baked into the image
    rag_top_k: int = 4

    # LLM
    claude_model: str = "claude-opus-5-5"
    claude_effort: str = "low"

    # First admin account (created by `python -m app.seed`)
    admin_email: str | None = None
    admin_password: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        # Neon / Render hand out postgres:// URLs; SQLAlchemy needs the psycopg driver named.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
