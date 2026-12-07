"""Text embeddings with Sentence Transformers (runs locally, no API key)."""
from __future__ import annotations

from functools import lru_cache

import numpy as np

MODEL_NAME = "all-MiniLM-L6-v2"
DIM = 384


@lru_cache(maxsize=1)
def get_model():
    """Load the model once; later calls reuse it."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME)


def embed(texts: list[str]) -> np.ndarray:
    """Return an (n, 384) array of unit-length vectors.

    Unit length means cosine similarity == dot product.
    """
    if not texts:
        return np.zeros((0, DIM), dtype=np.float32)
    return get_model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
