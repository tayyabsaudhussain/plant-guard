import numpy as np
from PIL import Image

from app.services.chunking import chunk_text
from app.services.classifier import Classifier
from app.services.images import looks_like_plant


def test_chunking_respects_size_and_keeps_text():
    text = "\n\n".join(f"Paragraph {i}. " + "word " * 60 for i in range(10))
    chunks = chunk_text(text, max_chars=500, overlap=80)
    assert len(chunks) > 1
    assert all(len(c) <= 500 + 80 + 400 for c in chunks)
    for i in range(10):
        assert any(f"Paragraph {i}." in c for c in chunks)


def test_chunking_long_paragraph_without_spaces():
    assert all(len(c) <= 900 for c in chunk_text("x" * 3000))


def test_chunking_empty():
    assert chunk_text("   ") == []


def test_leaf_colour_check():
    assert looks_like_plant(Image.new("RGB", (100, 100), (60, 140, 50)))
    assert looks_like_plant(Image.new("RGB", (100, 100), (140, 100, 40)))  # brown, diseased
    assert not looks_like_plant(Image.new("RGB", (100, 100), (20, 40, 200)))
    assert not looks_like_plant(Image.new("RGB", (100, 100), (128, 128, 128)))


def test_preprocess_shape_and_normalisation():
    c = Classifier("unused", "unused", image_size=224)
    x = c.preprocess(Image.new("RGB", (640, 480), (255, 255, 255)))
    assert x.shape == (1, 3, 224, 224)
    assert x.dtype == np.float32
    assert np.allclose(x[0, 0], (1 - 0.485) / 0.229, atol=1e-4)
