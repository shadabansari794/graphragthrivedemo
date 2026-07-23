"""Local embedding provider (sentence-transformers). No API key required.

Lazily loads the model so importing this module is cheap. Exposes a deterministic hash-based
fallback used only when the model can't be loaded (e.g. CI without the weights) so unit tests that
only need *similarity structure* still run — real ingestion always uses the transformer.
"""
from __future__ import annotations

import hashlib
from functools import lru_cache

import numpy as np

from common.logging import get_logger
from common.settings import get_settings

log = get_logger("embeddings")


@lru_cache(maxsize=1)
def _load_model():  # pragma: no cover - exercised only when weights are present
    from sentence_transformers import SentenceTransformer

    settings = get_settings()
    log.info("loading embedding model %s", settings.embed_model)
    return SentenceTransformer(settings.embed_model)


def _hash_embed(text: str, dim: int) -> np.ndarray:
    """Deterministic fallback: stable per-text pseudo-embedding. Not semantic, but repeatable."""
    vec = np.zeros(dim, dtype=np.float32)
    for token in text.lower().split():
        h = int(hashlib.md5(token.encode()).hexdigest(), 16)
        vec[h % dim] += 1.0
    norm = np.linalg.norm(vec)
    return vec / norm if norm else vec


class Embedder:
    """Encode text to unit-normalised vectors; cosine similarity == dot product."""

    def __init__(self, dim: int | None = None, use_fallback: bool = False) -> None:
        self.dim = dim or get_settings().embed_dim
        self.use_fallback = use_fallback

    def encode(self, texts: list[str]) -> np.ndarray:
        if not self.use_fallback:
            try:
                model = _load_model()
                arr = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
                return arr.astype(np.float32)
            except Exception as exc:  # pragma: no cover - environment-dependent
                log.warning("embedding model unavailable (%s); using hash fallback", exc)
                self.use_fallback = True
        return np.vstack([_hash_embed(t, self.dim) for t in texts])

    def encode_one(self, text: str) -> np.ndarray:
        return self.encode([text])[0]

    @staticmethod
    def cosine(a: np.ndarray, b: np.ndarray) -> float:
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        return float(np.dot(a, b) / denom) if denom else 0.0
