import io
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.deps import require_admin
from app.models import Disease, KBChunk, KBDocument, Prediction, User
from app.schemas import DiseaseIn, DiseaseOut, KBDocumentOut, StatsOut, UserOut
from app.services import rag

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

MAX_DOC_BYTES = 10 * 1024 * 1024


# ---------- Disease information (UC-5) ----------
@router.post("/diseases", response_model=DiseaseOut, status_code=status.HTTP_201_CREATED)
def create_disease(body: DiseaseIn, db: Session = Depends(get_db)) -> Disease:
    if db.scalar(select(Disease).where(Disease.label == body.label)):
        raise HTTPException(status.HTTP_409_CONFLICT, "A disease with this label exists")
    d = Disease(**body.model_dump())
    db.add(d)
    db.commit()
    db.refresh(d)
    _sync_disease_doc(db, d)
    return d


@router.put("/diseases/{disease_id}", response_model=DiseaseOut)
def update_disease(disease_id: int, body: DiseaseIn, db: Session = Depends(get_db)) -> Disease:
    d = db.get(Disease, disease_id)
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Disease not found")
    for k, v in body.model_dump().items():
        setattr(d, k, v)
    db.commit()
    db.refresh(d)
    _sync_disease_doc(db, d)
    return d


@router.delete("/diseases/{disease_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_disease(disease_id: int, db: Session = Depends(get_db)) -> None:
    d = db.get(Disease, disease_id)
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Disease not found")
    doc = db.scalar(select(KBDocument).where(KBDocument.title == disease_doc_title(d)))
    if doc:
        db.delete(doc)
    db.delete(d)
    db.commit()


def disease_doc_title(d: Disease) -> str:
    return f"Plant Guard disease sheet: {d.crop} - {d.name}"


def disease_doc_text(d: Disease) -> str:
    return "\n\n".join(
        part for part in [
            f"{d.crop} - {d.name}. {d.description}",
            f"Symptoms of {d.name} on {d.crop}:\n{d.symptoms}" if d.symptoms else "",
            f"Treatment of {d.name} on {d.crop}:\n{d.treatment}" if d.treatment else "",
            f"Prevention of {d.name} on {d.crop}:\n{d.prevention}" if d.prevention else "",
        ] if part
    )


def _sync_disease_doc(db: Session, d: Disease) -> None:
    """Keep the knowledge base in step with the disease table, so RAG sees edits."""
    rag.ingest_document(db, disease_doc_title(d), disease_doc_text(d),
                        source="Plant Guard disease table", disease_label=d.label)


# ---------- Knowledge base ----------
def _extract_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md"}:
        return data.decode("utf-8", errors="replace")
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)
    raise HTTPException(status.HTTP_400_BAD_REQUEST, "Upload a .pdf, .md or .txt file")


@router.post("/kb/documents", response_model=KBDocumentOut, status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile = File(...),
    title: str = Form(""),
    source: str = Form(""),
    disease_label: str | None = Form(None),
    db: Session = Depends(get_db),
) -> KBDocumentOut:
    data = file.file.read(MAX_DOC_BYTES + 1)
    if len(data) > MAX_DOC_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File is larger than 10 MB")
    text = _extract_text(file.filename or "", data)
    if len(text.strip()) < 50:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No readable text found in the file")
    doc = rag.ingest_document(db, title.strip() or Path(file.filename or "document").stem,
                              text, source=source.strip(), disease_label=disease_label or None)
    return KBDocumentOut.model_validate(doc).model_copy(
        update={"chunk_count": rag.chunk_count(db, doc.id)}
    )


@router.get("/kb/documents", response_model=list[KBDocumentOut])
def list_documents(db: Session = Depends(get_db)) -> list[KBDocumentOut]:
    counts = dict(db.execute(
        select(KBChunk.document_id, func.count()).group_by(KBChunk.document_id)
    ).all())
    docs = db.scalars(select(KBDocument).order_by(KBDocument.created_at.desc())).all()
    return [
        KBDocumentOut.model_validate(d).model_copy(update={"chunk_count": counts.get(d.id, 0)})
        for d in docs
    ]


@router.delete("/kb/documents/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(doc_id: int, db: Session = Depends(get_db)) -> None:
    doc = db.get(KBDocument, doc_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    db.delete(doc)
    db.commit()


# ---------- Users & stats ----------
@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.created_at.desc())).all()


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db)) -> StatsOut:
    def count(model) -> int:
        return db.scalar(select(func.count()).select_from(model)) or 0

    by_label = dict(db.execute(
        select(Prediction.label, func.count()).group_by(Prediction.label)
    ).all())
    return StatsOut(
        users=count(User), predictions=count(Prediction), diseases=count(Disease),
        kb_documents=count(KBDocument), kb_chunks=count(KBChunk),
        predictions_by_label={str(k): v for k, v in by_label.items()},
    )
