"""Load disease info, build the knowledge base, and create the first admin.

    python -m app.seed

Safe to run more than once: rows are upserted and documents re-ingested.
"""

import json
import logging
from pathlib import Path

from sqlalchemy import select

from app.core.config import BACKEND_DIR, get_settings
from app.core.db import SessionLocal, init_db
from app.core.logging import setup_logging
from app.core.security import hash_password
from app.models import Disease, User
from app.routers.admin import disease_doc_text, disease_doc_title
from app.services import rag

logger = logging.getLogger("plantguard.seed")
DATA_DIR = BACKEND_DIR / "data"


def seed_diseases(db) -> list[Disease]:
    rows = json.loads((DATA_DIR / "diseases.json").read_text())
    out = []
    for row in rows:
        d = db.scalar(select(Disease).where(Disease.label == row["label"]))
        if d is None:
            d = Disease(**row)
            db.add(d)
        else:
            for k, v in row.items():
                setattr(d, k, v)
        out.append(d)
    db.commit()
    logger.info("seeded %d diseases", len(out))
    return out


def seed_kb(db, diseases: list[Disease]) -> None:
    for d in diseases:
        rag.ingest_document(db, disease_doc_title(d), disease_doc_text(d),
                            source="Plant Guard disease table", disease_label=d.label)
    for path in sorted(Path(DATA_DIR / "kb").glob("*")):
        if path.suffix.lower() in {".md", ".txt"}:
            text = path.read_text()
            title = text.splitlines()[0].lstrip("# ").strip() or path.stem
            rag.ingest_document(db, title, text, source=f"data/kb/{path.name}")
        elif path.suffix.lower() == ".pdf":
            from pypdf import PdfReader

            text = "\n\n".join((p.extract_text() or "") for p in PdfReader(path).pages)
            rag.ingest_document(db, path.stem.replace("-", " "), text,
                                source=f"data/kb/{path.name}")
    logger.info("knowledge base ready")


def seed_admin(db) -> None:
    s = get_settings()
    if not (s.admin_email and s.admin_password):
        logger.info("ADMIN_EMAIL / ADMIN_PASSWORD not set; skipping admin account")
        return
    email = s.admin_email.lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        db.add(User(email=email, full_name="Administrator",
                    password_hash=hash_password(s.admin_password), role="admin"))
    else:
        user.role = "admin"
    db.commit()
    logger.info("admin account ready: %s", email)


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--if-empty", action="store_true",
                    help="only seed when the database has no diseases yet (used on deploy)")
    args = ap.parse_args()

    setup_logging()
    init_db()
    with SessionLocal() as db:
        if args.if_empty and db.scalar(select(Disease).limit(1)) is not None:
            logger.info("database already seeded; skipping")
        else:
            diseases = seed_diseases(db)
            seed_kb(db, diseases)
        seed_admin(db)


if __name__ == "__main__":
    main()
