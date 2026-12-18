"""Export the trained model to ONNX for the backend, and check the outputs match.

    python export_onnx.py            # writes ../backend/models/plant_guard.onnx + labels.json
"""

import argparse
import json
import shutil
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import torch

from common import IMAGE_SIZE, build_model


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", type=Path, default=Path("artifacts/best.pt"))
    ap.add_argument("--out-dir", type=Path, default=Path("../backend/models"))
    args = ap.parse_args()

    ckpt = torch.load(args.checkpoint, map_location="cpu")
    labels = ckpt["labels"]
    model = build_model(len(labels), pretrained=False)
    model.load_state_dict(ckpt["state_dict"])
    model.eval()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = args.out_dir / "plant_guard.onnx"
    dummy = torch.randn(1, 3, IMAGE_SIZE, IMAGE_SIZE)
    torch.onnx.export(
        model, dummy, onnx_path,
        input_names=["image"], output_names=["logits"],
        dynamic_axes={"image": {0: "batch"}, "logits": {0: "batch"}},
        opset_version=18,
    )
    # Newer PyTorch writes weights to a separate .data file; fold them into one file.
    data_file = onnx_path.with_name(onnx_path.name + ".data")
    onnx.save_model(onnx.load(str(onnx_path)), str(onnx_path), save_as_external_data=False)
    data_file.unlink(missing_ok=True)
    (args.out_dir / "labels.json").write_text(json.dumps(labels, indent=2))

    # Sanity check: ONNX and PyTorch should agree.
    x = torch.randn(4, 3, IMAGE_SIZE, IMAGE_SIZE)
    with torch.no_grad():
        expected = model(x).numpy()
    sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    got = sess.run(None, {"image": x.numpy()})[0]
    diff = float(np.abs(expected - got).max())
    print(f"max abs difference torch vs onnx: {diff:.2e}")
    assert diff < 1e-3, "ONNX output doesn't match PyTorch"

    for name in ("metrics_test.json", "confusion_matrix_test.png"):
        src = args.checkpoint.parent / name
        if src.exists():
            shutil.copy2(src, args.out_dir / name)
    size_mb = onnx_path.stat().st_size / 1e6
    print(f"exported {onnx_path} ({size_mb:.1f} MB) with {len(labels)} classes")


if __name__ == "__main__":
    main()
