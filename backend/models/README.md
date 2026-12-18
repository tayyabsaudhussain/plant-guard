# Model files

`ml/export_onnx.py` writes these here:

- `plant_guard.onnx`: the trained classifier (EfficientNet-B0, about 16 MB)
- `labels.json`: class names in the model's output order
- `metrics_test.json`, `confusion_matrix_test.png`: test-set results for the report

Until they exist, `/api/predict` returns 503 and `/api/health` shows `"model_loaded": false`.
