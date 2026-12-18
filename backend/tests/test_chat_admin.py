import pytest

from tests.conftest import register


def test_chat_answers_with_sources(client, user_headers):
    r = client.post("/api/chat", headers=user_headers,
                    json={"question": "How do I prevent late blight on potato?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["answer"]["content"] == "LLM ADVICE [1]"
    titles = [s["title"] for s in body["answer"]["sources"]]
    assert any("Late blight" in t for t in titles)

    sid = body["session_id"]
    r2 = client.post("/api/chat", headers=user_headers,
                     json={"question": "And on tomato?", "session_id": sid})
    assert r2.json()["session_id"] == sid
    msgs = client.get(f"/api/chat/sessions/{sid}", headers=user_headers).json()
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"]


def test_chat_session_is_private(client, user_headers):
    sid = client.post("/api/chat", headers=user_headers,
                      json={"question": "What is leaf mould?"}).json()["session_id"]
    other = register(client, "other2@example.com")
    assert client.get(f"/api/chat/sessions/{sid}", headers=other).status_code == 404
    r = client.post("/api/chat", headers=other, json={"question": "hi there", "session_id": sid})
    assert r.status_code == 404


def test_public_disease_list(client):
    r = client.get("/api/diseases?crop=potato")
    assert r.status_code == 200
    assert {d["name"] for d in r.json()} == {"Healthy", "Early blight", "Late blight"}


@pytest.mark.parametrize(
    "path", ["/api/admin/stats", "/api/admin/users", "/api/admin/kb/documents"]
)
def test_admin_routes_forbidden_for_users(client, user_headers, path):
    assert client.get(path, headers=user_headers).status_code == 403


def test_admin_manage_disease_updates_kb(client, admin_headers, user_headers):
    new = {"label": "Tomato___Powdery_mildew", "crop": "Tomato", "name": "Powdery mildew",
           "description": "White powdery fungal growth.", "symptoms": "- White powder on leaves",
           "prevention": "- Good air flow", "treatment": "- Remove infected leaves"}
    r = client.post("/api/admin/diseases", headers=admin_headers, json=new)
    assert r.status_code == 201, r.text
    did = r.json()["id"]

    new["description"] = "Updated: zucchiniword appears only here."
    assert client.put(f"/api/admin/diseases/{did}", headers=admin_headers,
                      json=new).status_code == 200
    docs = client.get("/api/admin/kb/documents", headers=admin_headers).json()
    assert any("Powdery mildew" in d["title"] for d in docs)

    ans = client.post("/api/chat", headers=user_headers,
                      json={"question": "zucchiniword powdery mildew"}).json()
    assert "Powdery mildew" in ans["answer"]["sources"][0]["title"]

    assert client.delete(f"/api/admin/diseases/{did}", headers=admin_headers).status_code == 204


def test_admin_upload_kb_document(client, admin_headers):
    text = ("Neem oil guide. " * 10 + "\n\n") * 3
    r = client.post("/api/admin/kb/documents", headers=admin_headers,
                    files={"file": ("neem.md", text.encode(), "text/markdown")},
                    data={"title": "Neem oil guide", "source": "test"})
    assert r.status_code == 201, r.text
    assert r.json()["chunk_count"] >= 1

    bad = client.post("/api/admin/kb/documents", headers=admin_headers,
                      files={"file": ("x.exe", b"MZ" * 100, "application/octet-stream")})
    assert bad.status_code == 400

    stats = client.get("/api/admin/stats", headers=admin_headers).json()
    assert stats["kb_documents"] >= 18
    assert stats["diseases"] == 15
