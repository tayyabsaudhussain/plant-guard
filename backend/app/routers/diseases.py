from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import Disease
from app.schemas import DiseaseOut

router = APIRouter(prefix="/diseases", tags=["diseases"])


@router.get("", response_model=list[DiseaseOut])
def list_diseases(crop: str | None = None, db: Session = Depends(get_db)):
    stmt = select(Disease).order_by(Disease.crop, Disease.is_healthy.desc(), Disease.name)
    if crop:
        stmt = stmt.where(Disease.crop.ilike(crop))
    return db.scalars(stmt).all()


@router.get("/{disease_id}", response_model=DiseaseOut)
def get_disease(disease_id: int, db: Session = Depends(get_db)) -> Disease:
    d = db.get(Disease, disease_id)
    if d is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Disease not found")
    return d
