"""Upload validation (FR-09) and storage."""

import io
import uuid
from pathlib import Path

import numpy as np
from PIL import Image, UnidentifiedImageError

from app.core.config import get_settings

ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}
MIN_SIDE = 64


class ImageRejected(ValueError):
    """Raised with a user-facing message when an upload can't be analysed."""


def load_and_validate(data: bytes) -> tuple[Image.Image, str]:
    s = get_settings()
    if not data:
        raise ImageRejected("The file is empty.")
    if len(data) > s.max_upload_mb * 1024 * 1024:
        raise ImageRejected(f"Image is larger than {s.max_upload_mb} MB.")
    try:
        probe = Image.open(io.BytesIO(data))
        probe.verify()  # catches truncated / corrupt files
        img = Image.open(io.BytesIO(data))
        fmt = img.format
        img = img.convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError):
        raise ImageRejected("That file isn't a readable image.") from None
    if fmt not in ALLOWED_FORMATS:
        raise ImageRejected("Please upload a JPG, PNG or WEBP image.")
    if min(img.size) < MIN_SIDE:
        raise ImageRejected(f"Image is too small (minimum {MIN_SIDE}x{MIN_SIDE} px).")
    if s.leaf_check and not looks_like_plant(img):
        raise ImageRejected(
            "This doesn't look like a plant leaf. Take a close photo of a single leaf "
            "in good light."
        )
    return img, ALLOWED_FORMATS[fmt]


def looks_like_plant(img: Image.Image, min_fraction: float = 0.12) -> bool:
    """Cheap first filter: enough green/yellow/brown (leaf-coloured) pixels.

    The trained model can add a `not_leaf` class for a stronger check.
    """
    hsv = np.asarray(img.resize((128, 128)).convert("HSV"), dtype=np.float32)
    hue = hsv[..., 0] * 360 / 255
    sat = hsv[..., 1] / 255
    val = hsv[..., 2] / 255
    plant = (hue >= 15) & (hue <= 170) & (sat >= 0.15) & (val >= 0.12)
    return float(plant.mean()) >= min_fraction


STORED_MAX_SIDE = 1024


def save_upload(img: Image.Image, ext: str) -> tuple[str, bytes]:
    """Re-encode a copy (strips metadata such as GPS), capped at 1024 px.

    Writes it to the upload folder as a cache and returns (file name, bytes);
    the bytes are stored in the database so the photo outlives the disk.
    """
    s = get_settings()
    Path(s.upload_dir).mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}.jpg"
    copy = img.convert("RGB")
    copy.thumbnail((STORED_MAX_SIDE, STORED_MAX_SIDE))
    buf = io.BytesIO()
    copy.save(buf, format="JPEG", quality=85)
    data = buf.getvalue()
    (Path(s.upload_dir) / name).write_bytes(data)
    return name, data
