"""Evaluate the trained model on the held-out test split (objective: >= 85% accuracy).

    python evaluate.py --data data/splits/test
    python evaluate.py --data path/to/real_phone_photos   # same class-folder layout

Writes artifacts/metrics.json, classification_report.txt and confusion_matrix.png.
"""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import torch  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from torch.utils.data import DataLoader  # noqa: E402
from torchvision import datasets  # noqa: E402

from common import build_model, eval_transform, pick_device  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/splits/test"))
    ap.add_argument("--checkpoint", type=Path, default=Path("artifacts/best.pt"))
    ap.add_argument("--out", type=Path, default=Path("artifacts"))
    ap.add_argument("--tag", default="test")
    args = ap.parse_args()

    device = pick_device()
    ckpt = torch.load(args.checkpoint, map_location="cpu")
    labels = ckpt["labels"]
    model = build_model(len(labels), pretrained=False)
    model.load_state_dict(ckpt["state_dict"])
    model.to(device).eval()

    ds = datasets.ImageFolder(args.data, transform=eval_transform)
    # Map this folder's class indices onto the model's label order.
    remap = torch.tensor([labels.index(c) for c in ds.classes])
    dl = DataLoader(ds, batch_size=64, num_workers=2)

    y_true, y_pred = [], []
    with torch.no_grad():
        for x, y in dl:
            y_pred += model(x.to(device)).argmax(1).cpu().tolist()
            y_true += remap[y].tolist()

    acc = accuracy_score(y_true, y_pred)
    macro_f1 = f1_score(y_true, y_pred, average="macro")
    present = sorted(set(y_true) | set(y_pred))
    names = [labels[i] for i in present]
    report = classification_report(y_true, y_pred, labels=present, target_names=names,
                                   digits=3, zero_division=0)
    print(report)
    print(f"accuracy {acc:.4f}   macro-F1 {macro_f1:.4f}   (target >= 0.85)")

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / f"classification_report_{args.tag}.txt").write_text(report)
    (args.out / f"metrics_{args.tag}.json").write_text(json.dumps(
        {"accuracy": acc, "macro_f1": macro_f1, "n_images": len(y_true),
         "data": str(args.data)}, indent=2))

    cm = confusion_matrix(y_true, y_pred, labels=present)
    short = [n.replace("___", ": ").replace("_", " ")[:28] for n in names]
    fig, ax = plt.subplots(figsize=(12, 10))
    ConfusionMatrixDisplay(cm, display_labels=short).plot(
        ax=ax, xticks_rotation=75, colorbar=False, cmap="Greens")
    ax.set_title(f"Plant Guard confusion matrix ({args.tag}, accuracy {acc:.1%})")
    fig.tight_layout()
    fig.savefig(args.out / f"confusion_matrix_{args.tag}.png", dpi=150)
    print(f"saved results to {args.out}")


if __name__ == "__main__":
    main()
