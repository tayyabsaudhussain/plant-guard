"""Text embeddings with fastembed (small ONNX model, no PyTorch needed on the server)."""

from functools import lru_cache

from app.core.config import get_settings


@lru_cache
def _model():
    from fastembed import TextEmbedding

    s = get_settings()
    return TextEmbedding(model_name=s.embedding_model, cache_dir=s.embedding_cache_dir)


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    return [vec.tolist() for vec in _model().embed(texts)]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]
