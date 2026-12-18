"""Langfuse tracing. If LANGFUSE_* keys aren't set, everything here is a no-op.

Every scan and chat answer also gets a local trace_id that is stored in the
database and written to the JSON logs, so a run can be followed end to end.
"""

import logging
import os
import uuid
from collections.abc import Callable

logger = logging.getLogger("plantguard.tracing")

ENABLED = bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))

_observe = None
if ENABLED:
    try:
        from langfuse import observe as _observe  # langfuse >= 3
    except ImportError:  # pragma: no cover
        logger.warning("LANGFUSE keys set but langfuse isn't installed; tracing off")
        ENABLED = False


def traced(name: str, as_type: str | None = None) -> Callable:
    """Decorator: wraps a function in a Langfuse span/generation when enabled."""

    def wrap(fn: Callable) -> Callable:
        if not ENABLED or _observe is None:
            return fn
        kwargs = {"name": name}
        if as_type:
            kwargs["as_type"] = as_type
        return _observe(**kwargs)(fn)

    return wrap


def new_trace_id() -> str:
    return uuid.uuid4().hex


def flush() -> None:
    if not ENABLED:
        return
    try:
        from langfuse import get_client

        get_client().flush()
    except Exception:  # pragma: no cover
        logger.exception("langfuse flush failed")
