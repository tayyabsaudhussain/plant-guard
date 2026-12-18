from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Auth ----------
class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=120)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(ORM):
    id: int
    email: str
    full_name: str
    role: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Diseases ----------
class DiseaseIn(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    crop: str = Field(min_length=1, max_length=60)
    name: str = Field(min_length=1, max_length=120)
    is_healthy: bool = False
    description: str = ""
    symptoms: str = ""
    prevention: str = ""
    treatment: str = ""


class DiseaseOut(ORM, DiseaseIn):
    id: int
    updated_at: datetime


# ---------- Predictions ----------
class Candidate(BaseModel):
    label: str
    name: str
    confidence: float


class Source(BaseModel):
    n: int
    title: str
    source: str
    excerpt: str


class AgentStep(BaseModel):
    step: str
    detail: str
    ms: int


class PredictionOut(ORM):
    id: int
    status: str
    label: str | None
    confidence: float
    image_url: str
    disease: DiseaseOut | None
    top_k: list[Candidate]
    advice: str
    sources: list[Source]
    steps: list[AgentStep]
    trace_id: str
    latency_ms: int
    created_at: datetime


class PredictionSummary(ORM):
    id: int
    status: str
    label: str | None
    disease_name: str | None
    confidence: float
    image_url: str
    created_at: datetime


# ---------- Chat ----------
class ChatIn(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    session_id: int | None = None


class ChatMessageOut(ORM):
    id: int
    role: str
    content: str
    sources: list[Source]
    created_at: datetime


class ChatOut(BaseModel):
    session_id: int
    answer: ChatMessageOut


class ChatSessionOut(ORM):
    id: int
    title: str
    created_at: datetime


# ---------- Knowledge base ----------
class KBDocumentOut(ORM):
    id: int
    title: str
    source: str
    disease_label: str | None
    created_at: datetime
    chunk_count: int = 0


class StatsOut(BaseModel):
    users: int
    predictions: int
    diseases: int
    kb_documents: int
    kb_chunks: int
    predictions_by_label: dict[str, int]
