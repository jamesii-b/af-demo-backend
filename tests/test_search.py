from collections.abc import Callable

from fastapi.testclient import TestClient

AuthFactory = Callable[[str], dict[str, str]]


def _create(client: TestClient, headers: dict[str, str], title: str, body: str) -> None:
    r = client.post("/api/notes", json={"title": title, "body": body}, headers=headers)
    assert r.status_code == 201, r.text


def test_search_matches_title_and_body(client: TestClient, make_user: AuthFactory) -> None:
    h = make_user("alice")
    _create(client, h, "Groceries", "milk, eggs, bread")
    _create(client, h, "Meeting notes", "discussed the bread budget")
    _create(client, h, "Travel", "book flights")

    r = client.get("/api/notes/search", params={"q": "bread"}, headers=h)
    assert r.status_code == 200
    data = r.json()
    assert data["total"] == 2
    assert {n["title"] for n in data["items"]} == {"Groceries", "Meeting notes"}

    r = client.get("/api/notes/search", params={"q": "travel"}, headers=h)
    assert [n["title"] for n in r.json()["items"]] == ["Travel"]


def test_search_only_returns_own_notes(client: TestClient, make_user: AuthFactory) -> None:
    alice = make_user("alice")
    bob = make_user("bob")
    _create(client, alice, "Alice plan", "launch")
    _create(client, bob, "Bob plan", "launch")

    r = client.get("/api/notes/search", params={"q": "launch"}, headers=bob)
    assert [n["title"] for n in r.json()["items"]] == ["Bob plan"]


def test_search_requires_query(client: TestClient, make_user: AuthFactory) -> None:
    h = make_user("alice")
    assert client.get("/api/notes/search", headers=h).status_code == 422
    assert client.get("/api/notes/search", params={"q": ""}, headers=h).status_code == 422


def test_search_requires_auth(client: TestClient) -> None:
    assert client.get("/api/notes/search", params={"q": "x"}).status_code == 401
