"""Claude calls. Returns None when the API isn't reachable, so callers can fall back
to the stored disease information instead of failing the whole request."""

import logging
from functools import lru_cache

import anthropic

from app.core.config import get_settings
from app.services.tracing import traced

logger = logging.getLogger("plantguard.llm")

# Models that accept server-side refusal fallbacks.
_FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-fable-5-1",
                    "claude-opus-5"}


@lru_cache
def _client() -> anthropic.Anthropic:
    # Reads ANTHROPIC_API_KEY (or an `ant auth login` profile) from the environment.
    return anthropic.Anthropic()


@traced("llm.generate", as_type="generation")
def generate(system: str, messages: list[dict], max_tokens: int = 8000) -> str | None:
    s = get_settings()
    params: dict = {
        "model": s.claude_model,
        "max_tokens": max_tokens,
        "system": system,
        "messages": messages,
        "output_config": {"effort": s.claude_effort},
    }
    try:
        client = _client()
        if s.claude_model in _FALLBACK_MODELS:
            response = client.beta.messages.create(
                **params,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        else:
            response = client.messages.create(**params)
    except anthropic.AuthenticationError:
        logger.error("Claude auth failed: set ANTHROPIC_API_KEY")
        return None
    except anthropic.RateLimitError:
        logger.warning("Claude rate limited after retries")
        return None
    except anthropic.APIStatusError as e:
        logger.error("Claude API error %s: %s", e.status_code, e.message)
        return None
    except anthropic.APIConnectionError:
        logger.error("Could not reach the Claude API")
        return None
    except TypeError:
        # No credentials configured at all ("Could not resolve authentication method").
        logger.error("No Claude credentials configured")
        return None

    if response.stop_reason == "refusal":
        logger.warning("Claude declined the request")
        return None
    text = "".join(b.text for b in response.content if b.type == "text").strip()
    return text or None
