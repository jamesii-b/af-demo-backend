from collections.abc import Callable

import jwt
from fastapi.testclient import TestClient

AuthFactory = Callable[[str], dict[str, str]]


def test_health(client: TestClient) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}


def test_register_returns_user(client: TestClient) -> None:
    r = client.post(
        "/api/auth/register",
        json={"username": "alice", "email": "Alice@Example.com", "password": "s3cret-pass"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["username"] == "alice"
    assert body["email"] == "alice@example.com"
    assert body["role"] == "user"
    assert "password" not in body and "password_hash" not in body


def test_register_rejects_duplicate_username(client: TestClient) -> None:
    payload = {"username": "bob", "email": "bob@example.com", "password": "s3cret-pass"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    payload["email"] = "other@example.com"
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 400
    assert isinstance(r.json()["detail"], str)


def test_register_validates_input(client: TestClient) -> None:
    r = client.post(
        "/api/auth/register",
        json={"username": "x", "email": "not-an-email", "password": "short"},
    )
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], str)


def test_login_wrong_password(client: TestClient, make_user: AuthFactory) -> None:
    make_user("carol")
    r = client.post("/api/auth/login", json={"username": "carol", "password": "wrong-password"})
    assert r.status_code == 401


def test_login_unknown_user(client: TestClient) -> None:
    r = client.post("/api/auth/login", json={"username": "ghost", "password": "whatever-pass"})
    assert r.status_code == 401


def test_me_requires_token(client: TestClient) -> None:
    assert client.get("/api/users/me").status_code == 401


def test_me_rejects_garbage_token(client: TestClient) -> None:
    r = client.get("/api/users/me", headers={"Authorization": "Bearer not.a.jwt"})
    assert r.status_code == 401


def test_me_rejects_token_signed_with_other_secret(client: TestClient) -> None:
    forged = jwt.encode({"sub": "1", "exp": 9999999999}, "some-other-secret-value-xxxxxxxxxx")
    r = client.get("/api/users/me", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_me_returns_current_user(client: TestClient, make_user: AuthFactory) -> None:
    headers = make_user("dave")
    r = client.get("/api/users/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["username"] == "dave"
