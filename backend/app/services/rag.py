"""Retrieval over the knowledge base (pgvector in production, numpy on SQLite)."""

from dataclasses import dataclass

import numpy as np
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import is_postgres
from app.models import KBChunk, KBDocument
from app.services import embeddings
from app.services.chunking import chunk_text
from app.services.tracing import traced


@dataclass
class Hit:
    chunk_id: int
    title: str
    source: str
    content: str
    score: float  # cosine similarity, higher is better


def ingest_document(
    db: Session,
    title: str,
    text: str,
    source: str = "",
    disease_label: str | None = None,
) -> KBDocument:
    """Chunk, embed and store one document. Replaces an existing doc with the same title."""
    existing = db.scalar(select(KBDocument).where(KBDocument.title == title))
    if existing:
        db.delete(existing)
        db.flush()
    chunks = chunk_text(text)
    vectors = embeddings.embed_texts(chunks)
    doc = KBDocument(title=title, source=source, disease_label=disease_label)
    doc.chunks = [
        KBChunk(chunk_index=i, content=c, embedding=v)
        for i, (c, v) in enumerate(zip(chunks, vectors, strict=True))
    ]
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@traced("rag.search")
def search(db: Session, query: str, k: int = 4, min_score: float = 0.2) -> list[Hit]:
    qvec = embeddings.embed_query(query)

    if is_postgres():
        distance = KBChunk.embedding.cosine_distance(qvec)
        rows = db.execute(
            select(KBChunk, KBDocument, distance.label("distance"))
            .join(KBDocument, KBChunk.document_id == KBDocument.id)
            .order_by(distance)
            .limit(k)
        ).all()
        hits = [
            Hit(c.id, d.title, d.source, c.content, 1.0 - float(dist)) for c, d, dist in rows
        ]
    else:
        rows = db.execute(
            select(KBChunk, KBDocument).join(KBDocument, KBChunk.document_id == KBDocument.id)
        ).all()
        if not rows:
            return []
        matrix = np.array([c.embedding for c, _ in rows], dtype=np.float32)
        q = np.array(qvec, dtype=np.float32)
        sims = matrix @ q / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(q) + 1e-9)
        order = np.argsort(sims)[::-1][:k]
        hits = [
            Hit(rows[i][0].id, rows[i][1].title, rows[i][1].source, rows[i][0].content,
                float(sims[i]))
            for i in order
        ]
    return [h for h in hits if h.score >= min_score]


def format_context(hits: list[Hit]) -> str:
    return "\n\n".join(
        f"[{i}] {h.title}\n{h.content}" for i, h in enumerate(hits, start=1)
    )


def to_sources(hits: list[Hit]) -> list[dict]:
    return [
        {
            "n": i,
            "title": h.title,
            "source": h.source,
            "excerpt": h.content[:280] + ("…" if len(h.content) > 280 else ""),
        }
        for i, h in enumerate(hits, start=1)
    ]


def chunk_count(db: Session, document_id: int) -> int:
    return db.scalar(
        select(func.count()).select_from(KBChunk).where(KBChunk.document_id == document_id)
    ) or 0
