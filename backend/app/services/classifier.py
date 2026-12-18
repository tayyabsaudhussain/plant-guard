"""Runs the trained CNN (exported to ONNX by ml/export_onnx.py)."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from app.core.config import get_settings

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class ModelNotReady(RuntimeError):
    pass


class Classifier:
    def __init__(self, model_path: str, labels_path: str, image_size: int = 224):
        self.model_path = Path(model_path)
        self.labels_path = Path(labels_path)
        self.image_size = image_size
        self._session = None
        self.labels: list[str] = []

    @property
    def ready(self) -> bool:
        return self.model_path.exists() and self.labels_path.exists()

    def _load(self) -> None:
        if self._session is not None:
            return
        if not self.ready:
            raise ModelNotReady(
                f"Model files not found ({self.model_path.name}, {self.labels_path.name}). "
                "Train and export the model first (see ml/README.md)."
            )
        import onnxruntime as ort

        self._session = ort.InferenceSession(
            str(self.model_path), providers=["CPUExecutionProvider"]
        )
        self.labels = json.loads(self.labels_path.read_text())

    def preprocess(self, img: Image.Image) -> np.ndarray:
        """FR-03: resize + normalise exactly as during training (ml/train.py)."""
        s = self.image_size
        # Resize shorter side to s*1.14 then centre-crop to s (matches eval transforms).
        short = int(round(s * 256 / 224))
        w, h = img.size
        scale = short / min(w, h)
        img = img.resize((max(s, round(w * scale)), max(s, round(h * scale))), Image.BILINEAR)
        w, h = img.size
        left, top = (w - s) // 2, (h - s) // 2
        img = img.crop((left, top, left + s, top + s))
        arr = np.asarray(img, dtype=np.float32) / 255.0
        arr = (arr - IMAGENET_MEAN) / IMAGENET_STD
        return arr.transpose(2, 0, 1)[None, ...].astype(np.float32)

    def predict(self, img: Image.Image, top_k: int = 3) -> list[dict]:
        self._load()
        x = self.preprocess(img)
        input_name = self._session.get_inputs()[0].name
        logits = self._session.run(None, {input_name: x})[0][0]
        exp = np.exp(logits - logits.max())
        probs = exp / exp.sum()
        order = np.argsort(probs)[::-1][:top_k]
        return [{"label": self.labels[i], "confidence": float(probs[i])} for i in order]


@lru_cache
def get_classifier() -> Classifier:
    s = get_settings()
    return Classifier(s.model_path, s.labels_path, s.image_size)
