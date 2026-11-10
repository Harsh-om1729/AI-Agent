"""embed(): turn sentences into vectors (lists of numbers) so we can find similar meaning.

Uses a small free model that runs on our own computer (no API, no key):
BAAI/bge-small-en-v1.5 via fastembed. First use downloads it once (~70 MB).
Each vector has length 1, so "how similar" = a simple dot product.
"""
import numpy as np

MODEL_NAME = "BAAI/bge-small-en-v1.5"
_model = None   # loaded on the first call, then reused


def normalise(vectors: np.ndarray) -> np.ndarray:
    """Make every row length 1 (a zero row stays zero)."""
    vectors = np.asarray(vectors, dtype=np.float32)
    if vectors.ndim == 1:
        vectors = vectors.reshape(1, -1)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (vectors / norms).astype(np.float32)


def embed(texts: list[str]) -> np.ndarray:
    """One row per text, float32, each row length 1."""
    global _model
    if _model is None:
        try:
            from fastembed import TextEmbedding   # imported here so tests don't need it
        except ImportError:
            raise RuntimeError("the 'fastembed' package is missing. Start the app with: python3 run.py")
        _model = TextEmbedding(model_name=MODEL_NAME)
    return normalise(np.array(list(_model.embed(list(texts))), dtype=np.float32))
