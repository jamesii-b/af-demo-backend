from collections.abc import Callable

from fastapi.testclient import TestClient

AuthFactory = Callable[[str], dict[str, str]]


def _create(client: TestClient, headers: dict[str, str], title: str, body: str = "b") -> int:
    r = client.post("/api/notes", json={"title": title, "body": body}, headers=headers)
    assert r.status_code == 201, r.text
    note_id: int = r.json()["id"]
    return note_id


def test_notes_require_auth(client: TestClient) -> None:
    assert client.get("/api/notes").status_code == 401
    assert client.post("/api/notes", json={"title": "t", "body": "b"}).status_code == 401


def test_crud_roundtrip(client: TestClient, make_user: AuthFactory) -> None:
    h = make_user("alice")
    r = client.post("/api/notes", json={"title": "First", "body": "hello"}, headers=h)
    assert r.status_code == 201
    note = r.json()
    assert note["title"] == "First" and note["body"] == "hello"

    r = client.get(f"/api/notes/{note['id']}", headers=h)
    assert r.status_code == 200 and r.json()["title"] == "First"

    r = client.put(
        f"/api/notes/{note['id']}", json={"title": "Edited", "body": "changed"}, headers=h
    )
    assert r.status_code == 200
    assert r.json()["title"] == "Edited" and r.json()["body"] == "changed"

    assert client.delete(f"/api/notes/{note['id']}", headers=h).status_code == 204
    assert client.get(f"/api/notes/{note['id']}", headers=h).status_code == 404


def test_list_is_paginated_and_scoped(client: TestClient, make_user: AuthFactory) -> None:
    alice = make_user("alice")
    bob = make_user("bob")
    for i in range(5):
        _create(client, alice, f"a{i}")
    _create(client, bob, "b0")

    r = client.get("/api/notes", params={"limit": 2, "offset": 0}, headers=alice)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2
    assert all(n["title"].startswith("a") for n in data["items"])

    r = client.get("/api/notes", params={"limit": 2, "offset": 4}, headers=alice)
    assert len(r.json()["items"]) == 1

    r = client.get("/api/notes", headers=bob)
    assert r.json()["total"] == 1


def test_list_rejects_invalid_pagination(client: TestClient, make_user: AuthFactory) -> None:
    h = make_user("alice")
    assert client.get("/api/notes", params={"limit": 0}, headers=h).status_code == 422
    assert client.get("/api/notes", params={"offset": -1}, headers=h).status_code == 422


def test_other_users_cannot_read_update_or_delete(
    client: TestClient, make_user: AuthFactory
) -> None:
    alice = make_user("alice")
    mallory = make_user("mallory")
    note_id = _create(client, alice, "private", "secret")

    assert client.get(f"/api/notes/{note_id}", headers=mallory).status_code == 404
    r = client.put(f"/api/notes/{note_id}", json={"title": "x", "body": "y"}, headers=mallory)
    assert r.status_code == 404
    assert client.delete(f"/api/notes/{note_id}", headers=mallory).status_code == 404

    r = client.get(f"/api/notes/{note_id}", headers=alice)
    assert r.status_code == 200
    assert r.json()["title"] == "private" and r.json()["body"] == "secret"


def test_create_validates_payload(client: TestClient, make_user: AuthFactory) -> None:
    h = make_user("alice")
    assert client.post("/api/notes", json={"title": "", "body": "b"}, headers=h).status_code == 422
    assert client.post("/api/notes", json={"body": "b"}, headers=h).status_code == 422
