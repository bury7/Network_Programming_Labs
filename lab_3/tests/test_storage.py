from contextlib import closing
lazy from collections.abc import Iterator
lazy from pathlib import Path

import pytest

from lab_3.storage import (
    Catalog,
    FileCatalog,
    FileUserStore,
    Items,
    MemoryCatalog,
    MemoryUserStore,
    NewItem,
    Users,
    UserStore,
    connect,
)

SHIRT: NewItem = {"name": "T-shirt", "price": 499.99, "color": "black"}
CAP: NewItem = {"name": "Cap", "price": 199.0, "color": "red"}
STORAGES = ["memory", "file", "sqlite"]


@pytest.fixture(params=STORAGES)
def catalog(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Items]:
    match request.param:
        case "memory":
            yield MemoryCatalog()
        case "file":
            yield FileCatalog(tmp_path / "catalog.json")
        case _:
            with closing(connect(tmp_path / "catalog.db")) as connection:
                yield Catalog(connection)


@pytest.fixture(params=STORAGES)
def users(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Users]:
    match request.param:
        case "memory":
            yield MemoryUserStore()
        case "file":
            yield FileUserStore(tmp_path / "users.json")
        case _:
            with closing(connect(tmp_path / "catalog.db")) as connection:
                yield UserStore(connection)


def test_add_and_get(catalog: Items) -> None:
    item = catalog.add_item(SHIRT)
    assert item == {"id": 1, **SHIRT}
    assert catalog.get_item(1) == item
    assert catalog.get_item(2) is None


def test_list_is_ordered_by_id(catalog: Items) -> None:
    catalog.add_item(SHIRT)
    catalog.add_item(CAP)
    assert [item["name"] for item in catalog.list_items()] == ["T-shirt", "Cap"]


def test_update(catalog: Items) -> None:
    catalog.add_item(SHIRT)
    assert catalog.update_item(1, CAP) == {"id": 1, **CAP}
    assert catalog.update_item(9, CAP) is None


def test_delete(catalog: Items) -> None:
    catalog.add_item(SHIRT)
    assert catalog.delete_item(1) is True
    assert catalog.delete_item(1) is False
    assert catalog.list_items() == []


def test_ids_are_not_reused(catalog: Items) -> None:
    catalog.add_item(SHIRT)
    catalog.delete_item(1)
    assert catalog.add_item(CAP)["id"] == 2


def test_replace_and_clear(catalog: Items) -> None:
    catalog.add_item(SHIRT)
    replaced = catalog.replace_items([CAP, SHIRT])
    assert [item["name"] for item in replaced] == ["Cap", "T-shirt"]
    assert catalog.list_items() == replaced
    catalog.clear()
    assert catalog.list_items() == []


def test_users(users: Users) -> None:
    users.save("admin", "secret")
    assert users.verify("admin", "secret") is True
    assert users.verify("admin", "wrong") is False
    assert users.verify("nobody", "secret") is False


def test_changing_a_password(users: Users) -> None:
    users.save("admin", "old")
    users.save("admin", "new")
    assert users.verify("admin", "new") is True
    assert users.verify("admin", "old") is False


def test_file_catalog_survives_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "catalog.json"
    FileCatalog(path).add_item(SHIRT)
    reopened = FileCatalog(path)
    assert reopened.list_items() == [{"id": 1, **SHIRT}]
    assert reopened.add_item(CAP)["id"] == 2


def test_file_users_survive_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "users.json"
    FileUserStore(path).save("admin", "secret")
    assert FileUserStore(path).verify("admin", "secret") is True
    assert "secret" not in path.read_text()
