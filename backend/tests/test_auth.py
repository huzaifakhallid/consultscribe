from fastapi.testclient import TestClient

from app.auth import make_token, token_valid
from app.main import app


def test_api_needs_login() -> None:
    with TestClient(app) as client:
        r = client.get("/api/consultations")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "login_required"


def test_wrong_password_refused() -> None:
    with TestClient(app) as client:
        r = client.post("/api/login", json={"password": "guess"})
        assert r.json()["error"]["code"] == "wrong_password"
        assert client.get("/api/session").json() == {"logged_in": False}


def test_login_then_logout() -> None:
    with TestClient(app) as client:
        client.post("/api/login", json={"password": "demo-pass"})
        assert client.get("/api/consultations").status_code == 200
        client.post("/api/logout")
        assert client.get("/api/consultations").status_code == 401


def test_token_expires_and_resists_tampering() -> None:
    token = make_token(1_000)
    assert token_valid(token, 1_001)
    assert not token_valid(token, 1_000 + 13 * 3600)
    expires, sig = token.split(".")
    assert not token_valid(f"{int(expires) + 999}.{sig}", 1_001)
    assert not token_valid("garbage", 1_001)
