from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.deps import get_current_user
from app.models import Prediction, User
from app.schemas import PredictionOut, PredictionSummary
from app.services.agent import run_scan
from app.services.classifier import Classifier, ModelNotReady, get_classifier
from app.services.images import ImageRejected, load_and_validate, save_upload

router = APIRouter(tags=["predictions"])


def image_url(name: str) -> str:
    return f"/uploads/{name}"


def to_out(p: Prediction) -> PredictionOut:
    return PredictionOut(
        id=p.id, status=p.status, label=p.label, confidence=p.confidence,
        image_url=image_url(p.image_path), disease=p.disease, top_k=p.top_k,
        advice=p.advice, sources=p.sources, steps=p.steps, trace_id=p.trace_id,
        latency_ms=p.latency_ms, created_at=p.created_at,
    )


@router.post("/predict", response_model=PredictionOut, status_code=status.HTTP_201_CREATED)
def predict(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    classifier: Classifier = Depends(get_classifier),
) -> PredictionOut:
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)  # sync endpoint: FastAPI runs it in a thread pool
    try:
        img, ext = load_and_validate(data)
    except ImageRejected as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from None

    try:
        result = run_scan(db, img, classifier)
    except ModelNotReady as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e)) from None

    name, stored = save_upload(img, ext)
    p = Prediction(
        user_id=user.id, image_path=name, image_data=stored, label=result.label,
        disease_id=result.disease.id if result.disease else None,
        confidence=result.confidence, top_k=result.top_k, status=result.status,
        advice=result.advice, sources=result.sources, steps=result.steps,
        trace_id=result.trace_id, latency_ms=result.latency_ms,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return to_out(p)


@router.get("/history", response_model=list[PredictionSummary])
def history(
    limit: int = 50, offset: int = 0,
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
) -> list[PredictionSummary]:
    rows = db.scalars(
        select(Prediction).where(Prediction.user_id == user.id)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .limit(min(limit, 100)).offset(offset)
    ).all()
    return [
        PredictionSummary(
            id=p.id, status=p.status, label=p.label,
            disease_name=p.disease.name if p.disease else None, confidence=p.confidence,
            image_url=image_url(p.image_path), created_at=p.created_at,
        )
        for p in rows
    ]


def _own(db: Session, pid: int, user: User) -> Prediction:
    p = db.get(Prediction, pid)
    if p is None or p.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Prediction not found")
    return p


@router.get("/history/{pid}", response_model=PredictionOut)
def history_item(pid: int, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)) -> PredictionOut:
    return to_out(_own(db, pid, user))


@router.delete("/history/{pid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_history_item(pid: int, user: User = Depends(get_current_user),
                        db: Session = Depends(get_db)) -> None:
    db.delete(_own(db, pid, user))
    db.commit()
