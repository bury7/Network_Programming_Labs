import json
import sqlite3
import threading
from typing import Any, Protocol, TypedDict
lazy from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    price REAL NOT NULL,
    color TEXT NOT NULL
);
"""
INSERT_ITEM = "INSERT INTO items (name, price, color) VALUES (:name, :price, :color) RETURNING *"
DUMMY_HASH = generate_password_hash("unused")

type Item = dict[str, Any]


class NewItem(TypedDict):
    name: str
    price: float
    color: str


class Users(Protocol):
    def save(self, username: str, password: str) -> None: ...
    def verify(self, username: str, password: str) -> bool: ...


class Items(Protocol):
    def list_items(self) -> list[Item]: ...
    def get_item(self, item_id: int) -> Item | None: ...
    def add_item(self, item: NewItem) -> Item: ...
    def update_item(self, item_id: int, item: NewItem) -> Item | None: ...
    def delete_item(self, item_id: int) -> bool: ...
    def replace_items(self, items: list[NewItem]) -> list[Item]: ...
    def clear(self) -> None: ...


def verify_hash(password_hash: str | None, password: str) -> bool:
    # Hash for unknown users too, so the response time does not reveal which usernames exist.
    password_matches = check_password_hash(password_hash or DUMMY_HASH, password)
    return password_hash is not None and password_matches


# Easy: users and products in dictionaries inside the program.


class MemoryUserStore:
    def __init__(self, hashes: dict[str, str] | None = None) -> None:
        self.hashes = hashes if hashes is not None else {}

    def save(self, username: str, password: str) -> None:
        self.hashes[username] = generate_password_hash(password)

    def verify(self, username: str, password: str) -> bool:
        return verify_hash(self.hashes.get(username), password)


class MemoryCatalog:
    def __init__(self) -> None:
        self.items: dict[int, Item] = {}
        self.next_id = 1
        self.lock = threading.Lock()

    def list_items(self) -> list[Item]:
        return [dict(item) for _, item in sorted(self.items.items())]

    def get_item(self, item_id: int) -> Item | None:
        item = self.items.get(item_id)
        return dict(item) if item else None

    def add_item(self, item: NewItem) -> Item:
        with self.lock:
            return dict(self._insert(item))

    def update_item(self, item_id: int, item: NewItem) -> Item | None:
        with self.lock:
            if item_id not in self.items:
                return None
            self.items[item_id] = {"id": item_id, **item}
            return dict(self.items[item_id])

    def delete_item(self, item_id: int) -> bool:
        with self.lock:
            return self.items.pop(item_id, None) is not None

    def replace_items(self, items: list[NewItem]) -> list[Item]:
        with self.lock:
            self.items.clear()
            return [dict(self._insert(item)) for item in items]

    def clear(self) -> None:
        with self.lock:
            self.items.clear()

    def _insert(self, item: NewItem) -> Item:
        stored = {"id": self.next_id, **item}
        self.items[self.next_id] = stored
        self.next_id += 1
        return stored


# Medium: users and products in JSON files, written after every change.


class FileUserStore(MemoryUserStore):
    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(json.loads(path.read_text()) if path.exists() else {})

    def save(self, username: str, password: str) -> None:
        super().save(username, password)
        write_json(self.path, self.hashes)


class FileCatalog(MemoryCatalog):
    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path
        if path.exists():
            data = json.loads(path.read_text())
            self.items = {item["id"]: item for item in data["items"]}
            self.next_id = data["next_id"]

    def add_item(self, item: NewItem) -> Item:
        return self._saved(super().add_item(item))

    def update_item(self, item_id: int, item: NewItem) -> Item | None:
        return self._saved(super().update_item(item_id, item))

    def delete_item(self, item_id: int) -> bool:
        return self._saved(super().delete_item(item_id))

    def replace_items(self, items: list[NewItem]) -> list[Item]:
        return self._saved(super().replace_items(items))

    def clear(self) -> None:
        super().clear()
        self._saved(None)

    def _saved[T](self, result: T) -> T:
        with self.lock:
            write_json(self.path, {"next_id": self.next_id, "items": self.list_items()})
        return result


def write_json(path: Path, data: object) -> None:
    # Write to a temporary file first, so a crash never leaves a half-written file behind.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2))
    temporary.replace(path)


# Hard: users and products in an SQLite database.


def connect(database: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    connection.executescript(SCHEMA)
    return connection


class UserStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def save(self, username: str, password: str) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?) "
                "ON CONFLICT (username) DO UPDATE SET password_hash = excluded.password_hash",
                (username, generate_password_hash(password)),
            )

    def verify(self, username: str, password: str) -> bool:
        row = self.connection.execute("SELECT password_hash FROM users WHERE username = ?", (username,)).fetchone()
        return verify_hash(row["password_hash"] if row else None, password)


class Catalog:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def list_items(self) -> list[Item]:
        return [dict(row) for row in self.connection.execute("SELECT * FROM items ORDER BY id")]

    def get_item(self, item_id: int) -> Item | None:
        row = self.connection.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        return dict(row) if row else None

    def add_item(self, item: NewItem) -> Item:
        with self.connection:
            return dict(self.connection.execute(INSERT_ITEM, item).fetchone())

    def update_item(self, item_id: int, item: NewItem) -> Item | None:
        with self.connection:
            row = self.connection.execute(
                "UPDATE items SET name = :name, price = :price, color = :color WHERE id = :id RETURNING *",
                {**item, "id": item_id},
            ).fetchone()
        return dict(row) if row else None

    def delete_item(self, item_id: int) -> bool:
        with self.connection:
            return self.connection.execute("DELETE FROM items WHERE id = ?", (item_id,)).rowcount > 0

    def replace_items(self, items: list[NewItem]) -> list[Item]:
        with self.connection:
            self.connection.execute("DELETE FROM items")
            return [dict(self.connection.execute(INSERT_ITEM, item).fetchone()) for item in items]

    def clear(self) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM items")
