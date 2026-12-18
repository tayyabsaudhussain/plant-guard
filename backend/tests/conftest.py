"""Test setup: temporary SQLite DB, fake classifier, fake embeddings, no real LLM calls."""

import hashlib
import io
import os
import re
import tempfile

_tmp = tempfile.mkdtemp(prefix="plantguard-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["JWT_SECRET"] = "test-secret-not-for-production-use-only"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "admin-test-password"
for key in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "ANTHROPIC_API_KEY"):
    os.environ.pop(key, None)

import numpy as np  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from app.core.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services import embeddings, llm  # noqa: E402
from app.services.classifier import get_classifier  # noqa: E402

DIM = 384


def fake_embed_texts(texts: list[str]) -> list[list[float]]:
    """Deterministic bag-of-words hashing, so retrieval still ranks by word overlap."""
    out = []
    for t in texts:
        v = np.zeros(DIM, dtype=np.float32)
        for w in re.findall(r"[a-z]+", t.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % DIM] += 1
        out.append(v.tolist())
    return out


class FakeClassifier:
    ready = True

    def __init__(self) -> None:
        self.next = [
            {"label": "Tomato___Early_blight", "confidence": 0.93},
            {"label": "Tomato___Target_Spot", "confidence": 0.04},
            {"label": "Tomato___healthy", "confidence": 0.02},
        ]

    def predict(self, img, top_k: int = 3):
        return self.next[:top_k]


@pytest.fixture(autouse=True)
def _patch(monkeypatch):
    monkeypatch.setattr(embeddings, "embed_texts", fake_embed_texts)
    monkeypatch.setattr(embeddings, "embed_query", lambda t: fake_embed_texts([t])[0])
    monkeypatch.setattr(llm, "generate", lambda system, messages, **kw: "LLM ADVICE [1]")


@pytest.fixture
def fake_classifier():
    return FakeClassifier()


@pytest.fixture
def client(fake_classifier, _patch):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    from app import seed

    with SessionLocal() as db:
        diseases = seed.seed_diseases(db)
        seed.seed_kb(db, diseases)
        seed.seed_admin(db)

    app.dependency_overrides[get_classifier] = lambda: fake_classifier
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def register(client, email="farmer@example.com", password="password123") -> dict:
    r = client.post("/api/auth/register", json={"email": email, "password": password,
                                                "full_name": "Test Farmer"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def login(client, email, password) -> dict:
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def leaf_png(color=(60, 140, 50), size=(256, 256)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def user_headers(client):
    return register(client)


@pytest.fixture
def admin_headers(client):
    return login(client, os.environ["ADMIN_EMAIL"], os.environ["ADMIN_PASSWORD"])
