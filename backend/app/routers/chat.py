from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.deps import get_current_user
from app.models import ChatMessage, ChatSession, User
from app.schemas import ChatIn, ChatMessageOut, ChatOut, ChatSessionOut
from app.services import chat as chat_service

router = APIRouter(prefix="/chat", tags=["chat"])


def _own_session(db: Session, sid: int, user: User) -> ChatSession:
    s = db.get(ChatSession, sid)
    if s is None or s.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat not found")
    return s


@router.post("", response_model=ChatOut)
def ask(body: ChatIn, user: User = Depends(get_current_user),
        db: Session = Depends(get_db)) -> ChatOut:
    if body.session_id is not None:
        session = _own_session(db, body.session_id, user)
    else:
        session = ChatSession(user_id=user.id)
        db.add(session)
        db.commit()
        db.refresh(session)
    reply = chat_service.answer(db, session, body.question.strip())
    return ChatOut(session_id=session.id, answer=ChatMessageOut.model_validate(reply))


@router.get("/sessions", response_model=list[ChatSessionOut])
def sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(ChatSession).where(ChatSession.user_id == user.id)
        .order_by(ChatSession.created_at.desc())
    ).all()


@router.get("/sessions/{sid}", response_model=list[ChatMessageOut])
def session_messages(sid: int, user: User = Depends(get_current_user),
                     db: Session = Depends(get_db)) -> list[ChatMessage]:
    return _own_session(db, sid, user).messages


@router.delete("/sessions/{sid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(sid: int, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)) -> None:
    db.delete(_own_session(db, sid, user))
    db.commit()
