"""The scan workflow: classify -> check confidence -> retrieve -> advise.

Each step is timed and recorded so the result page (and the demo) can show
exactly what the system did. The whole run is one Langfuse trace when enabled.
"""

import logging
import time
from dataclasses import dataclass, field

from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import log_event
from app.models import Disease
from app.services import llm, rag
from app.services.classifier import Classifier
from app.services.tracing import new_trace_id, traced

logger = logging.getLogger("plantguard.agent")

NOT_LEAF_LABEL = "not_leaf"

ADVICE_SYSTEM = """You are Plant Guard, an assistant that helps farmers and gardeners \
act on a leaf-disease prediction made by an image model.

Write short, practical advice in plain language for someone with no technical background.
Use only the reference passages provided. Cite them inline like [1] or [2].
If the passages don't cover something, say so rather than guessing.
Never present the prediction as certain: it is a preliminary screening, and the user
should confirm with a local agricultural extension officer before spraying chemicals.

Format, using these exact headings:
**What it is** (1-2 sentences)
**What to check on your plant** (2-4 bullets)
**What to do now** (3-5 bullets, cultural/organic options first)
**How to prevent it next time** (2-3 bullets)"""


@dataclass
class ScanResult:
    status: str  # ok | healthy | low_confidence
    label: str | None
    confidence: float
    disease: Disease | None
    top_k: list[dict]
    advice: str
    sources: list[dict] = field(default_factory=list)
    steps: list[dict] = field(default_factory=list)
    trace_id: str = ""
    latency_ms: int = 0


class _Steps:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, step: str, detail: str, started: float) -> None:
        self.items.append(
            {"step": step, "detail": detail, "ms": int((time.perf_counter() - started) * 1000)}
        )


def _names(db: Session, labels: list[str]) -> dict[str, Disease]:
    rows = db.scalars(select(Disease).where(Disease.label.in_(labels))).all()
    return {d.label: d for d in rows}


def _fallback_advice(d: Disease) -> str:
    parts = [f"**What it is**\n{d.description}"]
    if d.symptoms:
        parts.append(f"**What to check on your plant**\n{d.symptoms}")
    if d.treatment:
        parts.append(f"**What to do now**\n{d.treatment}")
    if d.prevention:
        parts.append(f"**How to prevent it next time**\n{d.prevention}")
    parts.append("_Preliminary screening only. Confirm with an agricultural extension officer._")
    return "\n\n".join(parts)


@traced("scan")
def run_scan(db: Session, img: Image.Image, classifier: Classifier) -> ScanResult:
    s = get_settings()
    trace_id = new_trace_id()
    t_start = time.perf_counter()
    steps = _Steps()

    # 1. Classify
    t = time.perf_counter()
    preds = classifier.predict(img, top_k=3)
    known = _names(db, [p["label"] for p in preds])
    top_k = [
        {
            "label": p["label"],
            "name": (f"{known[p['label']].crop}: {known[p['label']].name}"
                     if p["label"] in known else p["label"]),
            "confidence": round(p["confidence"], 4),
        }
        for p in preds
    ]
    top = top_k[0]
    steps.add("classify", f"{top['name']} ({top['confidence']:.0%})", t)

    # 2. Confidence gate
    t = time.perf_counter()
    if top["label"] == NOT_LEAF_LABEL or top["confidence"] < s.confidence_threshold:
        reason = (
            "model thinks this is not a leaf"
            if top["label"] == NOT_LEAF_LABEL
            else f"confidence below {s.confidence_threshold:.0%}"
        )
        steps.add("confidence_check", f"stopped: {reason}", t)
        advice = (
            "**The model isn't sure about this photo.**\n\n"
            "Please retake it: one leaf, filling most of the frame, in daylight, "
            "not blurry, with the affected side facing the camera.\n\n"
            "Most likely candidates:\n"
            + "\n".join(f"- {c['name']} ({c['confidence']:.0%})" for c in top_k
                        if c["label"] != NOT_LEAF_LABEL)
        )
        return _finish(ScanResult("low_confidence", top["label"], top["confidence"], None,
                                  top_k, advice), steps, trace_id, t_start)
    steps.add("confidence_check", "passed", t)

    disease = known.get(top["label"])
    if disease is None:
        steps.add("lookup", f"no disease record for {top['label']}", time.perf_counter())
        advice = "No information is stored for this class yet. An admin needs to add it."
        return _finish(ScanResult("ok", top["label"], top["confidence"], None, top_k, advice),
                       steps, trace_id, t_start)

    if disease.is_healthy:
        steps.add("lookup", "healthy leaf, no treatment needed", time.perf_counter())
        advice = (
            f"**Your {disease.crop.lower()} leaf looks healthy.**\n\n"
            f"{disease.prevention or disease.description}"
        )
        return _finish(ScanResult("healthy", top["label"], top["confidence"], disease, top_k,
                                  advice), steps, trace_id, t_start)

    # 3. Retrieve
    t = time.perf_counter()
    query = f"{disease.crop} {disease.name}: symptoms, treatment, prevention"
    hits = rag.search(db, query, k=s.rag_top_k)
    steps.add("retrieve", f"{len(hits)} passages from the knowledge base", t)

    # 4. Advise
    t = time.perf_counter()
    advice = None
    if hits:
        prompt = (
            f"Prediction: {disease.crop} - {disease.name} "
            f"(model confidence {top['confidence']:.0%}).\n\n"
            f"Reference passages:\n{rag.format_context(hits)}\n\n"
            "Write the advice for this user."
        )
        advice = llm.generate(ADVICE_SYSTEM, [{"role": "user", "content": prompt}])
    if advice:
        steps.add("advise", f"generated by {s.claude_model}", t)
    else:
        advice = _fallback_advice(disease)
        steps.add("advise", "used stored disease information (LLM unavailable)", t)

    return _finish(
        ScanResult("ok", top["label"], top["confidence"], disease, top_k, advice,
                   sources=rag.to_sources(hits)),
        steps, trace_id, t_start,
    )


def _finish(result: ScanResult, steps: _Steps, trace_id: str, t_start: float) -> ScanResult:
    result.steps = steps.items
    result.trace_id = trace_id
    result.latency_ms = int((time.perf_counter() - t_start) * 1000)
    log_event(logger, "scan.done", trace_id=trace_id, status=result.status,
              label=result.label, confidence=result.confidence,
              latency_ms=result.latency_ms, steps=result.steps)
    return result
