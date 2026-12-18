from tests.conftest import leaf_png, register


def upload(client, headers, data=None, name="leaf.png", ctype="image/png"):
    data = leaf_png() if data is None else data
    return client.post("/api/predict", headers=headers, files={"file": (name, data, ctype)})


def test_predict_disease_flow(client, user_headers):
    r = upload(client, user_headers)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["status"] == "ok"
    assert body["label"] == "Tomato___Early_blight"
    assert body["disease"]["name"] == "Early blight"
    assert body["advice"] == "LLM ADVICE [1]"
    assert body["sources"], "advice should cite knowledge-base passages"
    assert [s["step"] for s in body["steps"]] == [
        "classify", "confidence_check", "retrieve", "advise"]
    assert len(body["top_k"]) == 3
    assert body["image_url"].startswith("/uploads/")
    assert client.get(body["image_url"]).status_code == 200


def test_photo_survives_wiped_disk(client, user_headers):
    """Free hosts wipe the disk on restart; the photo must come back from the database."""
    import os
    from pathlib import Path

    url = upload(client, user_headers).json()["image_url"]
    name = url.rsplit("/", 1)[1]
    (Path(os.environ["UPLOAD_DIR"]) / name).unlink()
    r = client.get(url)
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/jpeg"
    assert r.content[:2] == b"\xff\xd8"  # JPEG header
    assert client.get("/uploads/does-not-exist.jpg").status_code == 404


def test_predict_falls_back_when_llm_down(client, user_headers, monkeypatch):
    from app.services import llm

    monkeypatch.setattr(llm, "generate", lambda *a, **k: None)
    body = upload(client, user_headers).json()
    assert "What to do now" in body["advice"]
    assert "LLM unavailable" in body["steps"][-1]["detail"]


def test_low_confidence(client, user_headers, fake_classifier):
    fake_classifier.next = [
        {"label": "Tomato___Early_blight", "confidence": 0.41},
        {"label": "Tomato___Target_Spot", "confidence": 0.38},
        {"label": "Tomato___healthy", "confidence": 0.21},
    ]
    body = upload(client, user_headers).json()
    assert body["status"] == "low_confidence"
    assert body["disease"] is None
    assert "retake" in body["advice"]


def test_healthy_leaf(client, user_headers, fake_classifier):
    fake_classifier.next = [{"label": "Potato___healthy", "confidence": 0.97}]
    body = upload(client, user_headers).json()
    assert body["status"] == "healthy"
    assert body["disease"]["is_healthy"] is True


def test_rejects_non_image(client, user_headers):
    r = upload(client, user_headers, data=b"not an image", name="x.png")
    assert r.status_code == 400


def test_rejects_non_leaf_image(client, user_headers):
    r = upload(client, user_headers, data=leaf_png(color=(20, 40, 200)))
    assert r.status_code == 400
    assert "leaf" in r.json()["detail"]


def test_rejects_tiny_image(client, user_headers):
    r = upload(client, user_headers, data=leaf_png(size=(20, 20)))
    assert r.status_code == 400


def test_model_missing_returns_503(client, user_headers):
    from app.main import app
    from app.services.classifier import Classifier, get_classifier

    app.dependency_overrides[get_classifier] = lambda: Classifier("/nope.onnx", "/nope.json")
    r = upload(client, user_headers)
    assert r.status_code == 503


def test_history_is_private(client, user_headers):
    pid = upload(client, user_headers).json()["id"]
    hist = client.get("/api/history", headers=user_headers).json()
    assert [h["id"] for h in hist] == [pid]
    assert hist[0]["disease_name"] == "Early blight"

    other = register(client, "other@example.com")
    assert client.get("/api/history", headers=other).json() == []
    assert client.get(f"/api/history/{pid}", headers=other).status_code == 404
    assert client.delete(f"/api/history/{pid}", headers=other).status_code == 404

    assert client.delete(f"/api/history/{pid}", headers=user_headers).status_code == 204
    assert client.get("/api/history", headers=user_headers).json() == []
