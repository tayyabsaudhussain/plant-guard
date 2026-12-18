from tests.conftest import login, register


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_login_me(client):
    headers = register(client, "a@example.com")
    me = client.get("/api/auth/me", headers=headers).json()
    assert me["email"] == "a@example.com"
    assert me["role"] == "user"
    headers2 = login(client, "A@example.com", "password123")  # email is case-insensitive
    assert client.get("/api/auth/me", headers=headers2).status_code == 200


def test_duplicate_email_rejected(client):
    register(client, "dup@example.com")
    r = client.post("/api/auth/register",
                    json={"email": "dup@example.com", "password": "password123"})
    assert r.status_code == 409


def test_short_password_rejected(client):
    r = client.post("/api/auth/register", json={"email": "x@example.com", "password": "short"})
    assert r.status_code == 422


def test_wrong_password(client):
    register(client, "b@example.com")
    r = client.post("/api/auth/login", json={"email": "b@example.com", "password": "nope-nope"})
    assert r.status_code == 401


def test_protected_routes_need_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/auth/me",
                      headers={"Authorization": "Bearer garbage"}).status_code == 401
