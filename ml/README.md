# Training the Plant Guard classifier

## Easiest: the Colab notebook

Open `ml/train_colab.ipynb` in Google Colab (File → Upload notebook, or from GitHub),
switch to a **T4 GPU**, add a read-only GitHub token as the Colab secret `GH_TOKEN`
(instructions are in the notebook), and run all cells. It downloads PlantVillage from
Kaggle, trains, evaluates, exports, and gives you a zip to unzip into `backend/models/`.
Set `QUICK_RUN = True` first for a 5-minute check that everything works.

The steps below are what the notebook runs, if you'd rather run them yourself.

## Running the scripts directly

Train on a free Google Colab GPU (Runtime → Change runtime type → T4 GPU). On a CPU
it works but is slow.

## 1. Get the data

Download the **PlantVillage** dataset (for example the Kaggle "PlantVillage Dataset",
`color` folder). It has one folder per class, e.g. `Tomato___Early_blight`.

We use 15 classes: bell pepper (2), potato (3), tomato (10). They are listed in
`common.py`. PlantVillage has no chilli class. To add chilli, collect a chilli leaf
dataset, add its folders to `CLASSES`, and add matching rows to
`backend/data/diseases.json`.

Optional `not_leaf` class: put a few hundred random non-leaf photos (people, rooms, food,
sky) in one folder and pass `--not-leaf`. This lets the model refuse non-leaf uploads.

## 2. Run

```bash
pip install -r requirements.txt
python prepare_data.py --source /path/to/plantvillage/color --out data/splits
python train.py --data data/splits --epochs 15
python evaluate.py --data data/splits/test            # target: accuracy >= 0.85
python export_onnx.py                                 # writes ../backend/models/
```

On Colab, zip `artifacts/` and `backend/models/` and download them, or run
`export_onnx.py --out-dir models` and copy `models/` into `backend/models/` locally.

## 3. Test on real photos (important)

PlantVillage photos are single leaves on plain backgrounds. Real phone photos are harder,
and graders often try their own. Collect 5-10 real photos per class (your own, or the
**PlantDoc** dataset), put them in the same folder layout, and run:

```bash
python evaluate.py --data path/to/real_photos --tag real
```

Report both numbers. If the real-photo accuracy is much lower, add some PlantDoc images to
the training split and retrain.

## Notes for the report

- Model: EfficientNet-B0 pretrained on ImageNet, new classification head, two-phase
  fine-tuning (head only, then all layers), label smoothing, early stopping on
  validation accuracy.
- Split: 70 / 15 / 15, stratified per class, fixed seed (42).
- Known limitation: PlantVillage can contain several photos of the same leaf, so a random
  split can overstate test accuracy. The real-photo test above is the honest number.
- `evaluate.py` saves the confusion matrix and per-class precision/recall/F1.
