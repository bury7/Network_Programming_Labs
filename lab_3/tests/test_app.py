import base64
lazy from collections.abc import Iterator
lazy from pathlib import Path

import pytest
lazy from flask.testing import FlaskClient

from lab_3 import app as app_module
from lab_3.storage import MemoryCatalog, MemoryUserStore

AUTH = {"Authorization": "Basic " + base64.b64encode(b"admin:secret").decode()}
SHIRT = {"name": "T-shirt", "price": 499.99, "color": "black"}


@pytest.fixture(params=["memory", "file", "sqlite"])
def client(request: pytest.FixtureRequest, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[FlaskClient]:
    app = app_module.app
    monkeypatch.setitem(app.config, "STORAGE", request.param)
    monkeypatch.setattr(app_module, "DATABASE", tmp_path / "catalog.db")
    monkeypatch.setattr(app_module, "USERS_FILE", tmp_path / "users.json")
    monkeypatch.setattr(app_module, "CATALOG_FILE", tmp_path / "catalog.json")
    monkeypatch.setattr(app_module, "memory_users", MemoryUserStore())
    monkeypatch.setattr(app_module, "memory_catalog", MemoryCatalog())
    app_module.file_catalog.cache_clear()
    if request.param == "memory":
        app_module.memory_users.save("admin", "secret")
    else:
        result = app.test_cli_runner().invoke(args=["add-user", "admin", "--password", "secret"])
        assert f"saved to the {request.param} storage" in result.output
    yield app.test_client()
    app_module.file_catalog.cache_clear()


def test_requires_basic_auth(client: FlaskClient) -> None:
    response = client.get("/items")
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"].startswith("Basic")


def test_crud(client: FlaskClient) -> None:
    created = client.post("/items", json=SHIRT, headers=AUTH)
    assert created.status_code == 201
    assert created.headers["Location"] == "/items/1"
    assert client.get("/items", headers=AUTH).get_json() == [{"id": 1, **SHIRT}]
    updated = client.put("/items/1", json={**SHIRT, "price": 399.0}, headers=AUTH)
    assert updated.get_json()["price"] == 399.0
    assert client.delete("/items/1", headers=AUTH).status_code == 204
    assert client.get("/items/1", headers=AUTH).status_code == 404


def test_replace_and_delete_all(client: FlaskClient) -> None:
    replaced = client.put("/items", json=[SHIRT, SHIRT], headers=AUTH)
    assert len(replaced.get_json()) == 2
    assert client.delete("/items", headers=AUTH).status_code == 204
    assert client.get("/items", headers=AUTH).get_json() == []


def test_invalid_item(client: FlaskClient) -> None:
    response = client.post("/items", json={"name": "T-shirt"}, headers=AUTH)
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_add_user_is_not_available_for_dictionary_storage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(app_module.app.config, "STORAGE", "memory")
    result = app_module.app.test_cli_runner().invoke(args=["add-user", "admin", "--password", "secret"])
    assert result.exit_code != 0
    assert "CATALOG_USERNAME" in result.output


@pytest.mark.parametrize(
    "body",
    [
        ["not", "an", "object"],
        {"name": " ", "price": 1, "color": "red"},
        {"name": "Cap", "price": True, "color": "red"},
        {"name": "Cap", "price": -1, "color": "red"},
        {"name": "Cap", "price": 1, "color": ""},
    ],
)
def test_validation(client: FlaskClient, body: object) -> None:
    assert client.post("/items", json=body, headers=AUTH).status_code == 400


def test_replace_needs_a_list(client: FlaskClient) -> None:
    assert client.put("/items", json=SHIRT, headers=AUTH).status_code == 400


def test_missing_item(client: FlaskClient) -> None:
    assert client.put("/items/9", json=SHIRT, headers=AUTH).status_code == 404
    assert client.delete("/items/9", headers=AUTH).status_code == 404
