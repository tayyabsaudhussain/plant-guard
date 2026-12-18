"""Fine-tune EfficientNet-B0 on the prepared splits.

    python train.py --data data/splits --epochs 15

Two phases: train only the new head for a couple of epochs, then unfreeze everything
with a lower learning rate. Saves the best model (by validation accuracy) to
artifacts/best.pt plus labels.json and history.json.
"""

import argparse
import json
import time
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets

from common import build_model, eval_transform, pick_device, train_transform


def run_epoch(model, loader, device, criterion, optimizer=None):
    training = optimizer is not None
    model.train(training)
    total, correct, loss_sum = 0, 0, 0.0
    with torch.set_grad_enabled(training):
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            logits = model(x)
            loss = criterion(logits, y)
            if training:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            loss_sum += loss.item() * x.size(0)
            correct += (logits.argmax(1) == y).sum().item()
            total += x.size(0)
    return loss_sum / total, correct / total


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("data/splits"))
    ap.add_argument("--out", type=Path, default=Path("artifacts"))
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--head-epochs", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--patience", type=int, default=4)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()

    device = pick_device()
    print(f"device: {device}")
    args.out.mkdir(parents=True, exist_ok=True)

    train_ds = datasets.ImageFolder(args.data / "train", transform=train_transform)
    val_ds = datasets.ImageFolder(args.data / "val", transform=eval_transform)
    assert train_ds.classes == val_ds.classes, "train/val class folders differ"
    labels = train_ds.classes
    (args.out / "labels.json").write_text(json.dumps(labels, indent=2))
    print(f"{len(labels)} classes, {len(train_ds)} train / {len(val_ds)} val images")

    train_dl = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True,
                          num_workers=args.workers, pin_memory=device.type == "cuda")
    val_dl = DataLoader(val_ds, batch_size=args.batch_size, num_workers=args.workers)

    model = build_model(len(labels)).to(device)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)

    # Phase 1: head only
    for p in model.features.parameters():
        p.requires_grad = False
    optimizer = torch.optim.AdamW(model.classifier.parameters(), lr=args.lr)

    history, best_acc, bad_epochs = [], 0.0, 0
    for epoch in range(1, args.epochs + 1):
        if epoch == args.head_epochs + 1:  # Phase 2: fine-tune everything
            for p in model.features.parameters():
                p.requires_grad = True
            optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr / 10,
                                          weight_decay=1e-4)
            scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
                optimizer, T_max=args.epochs - args.head_epochs)

        t0 = time.time()
        tr_loss, tr_acc = run_epoch(model, train_dl, device, criterion, optimizer)
        va_loss, va_acc = run_epoch(model, val_dl, device, criterion)
        if epoch > args.head_epochs:
            scheduler.step()

        history.append({"epoch": epoch, "train_loss": tr_loss, "train_acc": tr_acc,
                        "val_loss": va_loss, "val_acc": va_acc})
        print(f"epoch {epoch:2d}  train {tr_loss:.3f}/{tr_acc:.3f}  "
              f"val {va_loss:.3f}/{va_acc:.3f}  ({time.time() - t0:.0f}s)")

        if va_acc > best_acc:
            best_acc, bad_epochs = va_acc, 0
            torch.save({"state_dict": model.state_dict(), "labels": labels},
                       args.out / "best.pt")
        else:
            bad_epochs += 1
            if bad_epochs >= args.patience and epoch > args.head_epochs:
                print("early stopping")
                break

    (args.out / "history.json").write_text(json.dumps(history, indent=2))
    print(f"best val accuracy: {best_acc:.4f}  -> {args.out / 'best.pt'}")


if __name__ == "__main__":
    main()
