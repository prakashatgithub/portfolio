"""Loads the local embedding model (ADR-0003). The files come from scripts/fetch_embedding_model.py."""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path

import numpy as np

MODEL_NAME = "BAAI/bge-small-en-v1.5"
_ROOT = Path(__file__).resolve().parents[3]


class EmbeddingModelError(RuntimeError):
    """The model files are missing."""


def model_dir() -> Path:
    return Path(os.getenv("EMBEDDING_MODEL_DIR", "") or _ROOT / "models" / "bge-small-en-v1.5")


class Embedder:
    def __init__(self) -> None:
        folder = model_dir()
        if not (folder / "model_optimized.onnx").exists():
            raise EmbeddingModelError("Run: python -m scripts.fetch_embedding_model")
        from fastembed import TextEmbedding

        self._model = TextEmbedding(MODEL_NAME, specific_model_path=str(folder), threads=2)

    def many(self, texts: Iterable[str]) -> list[np.ndarray]:
        return [_unit(v) for v in self._model.embed(list(texts), batch_size=16)]

    def __call__(self, text: str) -> np.ndarray:
        return self.many([text])[0]


def _unit(vector: np.ndarray) -> np.ndarray:
    return (vector / np.linalg.norm(vector)).astype(np.float32)
