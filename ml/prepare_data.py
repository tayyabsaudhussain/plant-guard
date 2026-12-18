"""Pick the in-scope classes from PlantVillage and split them 70/15/15.

    python prepare_data.py --source /path/to/plantvillage/color --out data/splits
    python prepare_data.py --source ... --not-leaf /path/to/random_images   # optional

--source is the PlantVillage folder that has one sub-folder per class
(e.g. the "color" folder of the Kaggle "PlantVillage Dataset").
--not-leaf is a folder of random non-leaf photos (people, rooms, food, sky...) used to
train an extra "not_leaf" class, so the model can refuse non-leaf uploads.
"""

import argparse
import json
import random
import shutil
from pathlib import Path

from common import CLASSES, NOT_LEAF

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def images_in(folder: Path) -> list[Path]:
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in IMAGE_EXTS)


def split(items: list[Path], seed: int) -> dict[str, list[Path]]:
    items = items[:]
    random.Random(seed).shuffle(items)
    n = len(items)
    n_train, n_val = int(n * 0.70), int(n * 0.15)
    return {
        "train": items[:n_train],
        "val": items[n_train:n_train + n_val],
        "test": items[n_train + n_val:],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("data/splits"))
    ap.add_argument("--not-leaf", type=Path, default=None)
    ap.add_argument("--max-per-class", type=int, default=0, help="0 = no limit")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    if args.out.exists():
        shutil.rmtree(args.out)

    sources = {c: args.source / c for c in CLASSES}
    if args.not_leaf:
        sources[NOT_LEAF] = args.not_leaf

    summary = {}
    for cls, folder in sources.items():
        if not folder.is_dir():
            raise SystemExit(f"Missing class folder: {folder}")
        files = images_in(folder)
        if args.max_per_class:
            random.Random(args.seed).shuffle(files)
            files = files[: args.max_per_class]
        parts = split(files, args.seed)
        for part, paths in parts.items():
            dest = args.out / part / cls
            dest.mkdir(parents=True, exist_ok=True)
            for p in paths:
                shutil.copy2(p, dest / p.name)
        summary[cls] = {k: len(v) for k, v in parts.items()}
        print(f"{cls:50s} {summary[cls]}")

    (args.out / "summary.json").write_text(json.dumps(summary, indent=2))
    print(f"\nWrote splits to {args.out}")


if __name__ == "__main__":
    main()
