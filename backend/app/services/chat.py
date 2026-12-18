"""'Plant Doctor' chat: retrieval-augmented answers with citations."""

import logging
import time

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import log_event
from app.models import ChatMessage, ChatSession
from app.services import llm, rag
from app.services.tracing import new_trace_id, traced

logger = logging.getLogger("plantguard.chat")

CHAT_SYSTEM = """You are Plant Doctor, the question-answering assistant inside Plant Guard, \
an app that screens tomato, potato and pepper leaves for disease.

Answer using only the reference passages in the latest message, and cite them inline \
like [1]. If the passages don't answer the question, say you don't have that \
information and suggest asking a local agricultural extension officer. Keep answers \
short and practical, in plain language. Do not give dosages for chemical products; \
tell the user to follow the product label and local regulations."""

HISTORY_TURNS = 6


@traced("chat.answer")
def answer(db: Session, session: ChatSession, question: str) -> ChatMessage:
    s = get_settings()
    trace_id = new_trace_id()
    t0 = time.perf_counter()

    # Earlier turns (stored as user/assistant pairs), read before adding the new question.
    history = [
        {"role": m.role, "content": m.content}
        for m in session.messages[-(HISTORY_TURNS * 2):]
    ]
    db.add(ChatMessage(session_id=session.id, role="user", content=question, sources=[]))
    db.flush()

    hits = rag.search(db, question, k=s.rag_top_k)
    context = rag.format_context(hits) if hits else "(no relevant passages found)"
    messages = history + [
        {"role": "user", "content": f"Reference passages:\n{context}\n\nQuestion: {question}"}
    ]

    text = llm.generate(CHAT_SYSTEM, messages) if hits else None
    if text is None:
        if hits:
            text = ("I couldn't reach the language model, so here are the most relevant "
                    "passages from the knowledge base:\n\n"
                    + "\n\n".join(f"[{i}] {h.content[:400]}" for i, h in enumerate(hits, 1)))
        else:
            text = ("I don't have information about that in the Plant Guard knowledge base. "
                    "A local agricultural extension officer is the best person to ask.")

    reply = ChatMessage(session_id=session.id, role="assistant", content=text,
                        sources=rag.to_sources(hits), trace_id=trace_id)
    db.add(reply)
    if session.title == "New chat":
        session.title = question[:80]
    db.commit()
    db.refresh(reply)
    log_event(logger, "chat.answer", trace_id=trace_id, session_id=session.id,
              hits=len(hits), latency_ms=int((time.perf_counter() - t0) * 1000))
    return reply
