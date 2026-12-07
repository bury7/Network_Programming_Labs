import json
import os
from contextlib import closing
from functools import cache
from pathlib import Path
lazy import sqlite3

import click
from flask import Flask, abort, g, jsonify, request, url_for
from werkzeug.datastructures import WWWAuthenticate
from werkzeug.exceptions import HTTPException
lazy from flask.typing import ResponseReturnValue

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

DATA_DIR = Path(__file__).parent
DATABASE = DATA_DIR / "catalog.db"
USERS_FILE = DATA_DIR / "users.json"
CATALOG_FILE = DATA_DIR / "catalog.json"
STORAGES = ("memory", "file", "sqlite")
MAX_PRICE = 1_000_000_000

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
app.config["STORAGE"] = os.getenv("CATALOG_STORAGE", "sqlite")
if app.config["STORAGE"] not in STORAGES:
    message = f"CATALOG_STORAGE must be one of: {', '.join(STORAGES)}"
    raise SystemExit(message)

# The dictionary users are taken from the environment, so no password is written in the code.
memory_users = MemoryUserStore()
if os.getenv("CATALOG_USERNAME") and os.getenv("CATALOG_PASSWORD"):
    memory_users.save(os.environ["CATALOG_USERNAME"], os.environ["CATALOG_PASSWORD"])
memory_catalog = MemoryCatalog()


@cache
def file_catalog() -> FileCatalog:
    return FileCatalog(CATALOG_FILE)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = connect(DATABASE)
    return g.db


def get_users() -> Users:
    match app.config["STORAGE"]:
        case "memory":
            return memory_users
        case "file":
            # Read on every request, so users added with add-user work without a restart.
            return FileUserStore(USERS_FILE)
        case _:
            return UserStore(get_db())


def get_catalog() -> Items:
    match app.config["STORAGE"]:
        case "memory":
            return memory_catalog
        case "file":
            return file_catalog()
        case _:
            return Catalog(get_db())


@app.teardown_appcontext
def close_db(_error: BaseException | None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


@app.errorhandler(HTTPException)
def handle_http_error(error: HTTPException) -> ResponseReturnValue:
    response = error.get_response()
    response.data = json.dumps({"error": error.description})
    response.content_type = "application/json"
    return response


@app.before_request
def authenticate() -> None:
    auth = request.authorization
    users = get_users()
    if auth is None or auth.type != "basic" or not users.verify(auth.username or "", auth.password or ""):
        abort(
            401,
            "Valid username and password are required",
            www_authenticate=WWWAuthenticate("basic", {"realm": "Catalog"}),
        )


def parse_item(data: object) -> NewItem:
    if not isinstance(data, dict):
        abort(400, "Expected a JSON object with name, price and color")
    name, price, color = data.get("name"), data.get("price"), data.get("color")
    if not isinstance(name, str) or not name.strip():
        abort(400, "name must be a non-empty string")
    if isinstance(price, bool) or not isinstance(price, int | float) or not 0 <= price <= MAX_PRICE:
        abort(400, f"price must be a number from 0 to {MAX_PRICE}")
    if not isinstance(color, str) or not color.strip():
        abort(400, "color must be a non-empty string")
    return {"name": name.strip(), "price": float(price), "color": color.strip()}


@app.get("/items")
def list_items() -> ResponseReturnValue:
    return jsonify(get_catalog().list_items())


@app.post("/items")
def create_item() -> ResponseReturnValue:
    item = get_catalog().add_item(parse_item(request.get_json(silent=True)))
    return jsonify(item), 201, {"Location": url_for("get_item", item_id=item["id"])}


@app.put("/items")
def replace_items() -> ResponseReturnValue:
    data = request.get_json(silent=True)
    if not isinstance(data, list):
        abort(400, "Expected a JSON array of items")
    return jsonify(get_catalog().replace_items([parse_item(entry) for entry in data]))


@app.delete("/items")
def delete_items() -> ResponseReturnValue:
    get_catalog().clear()
    return "", 204


@app.get("/items/<int:item_id>")
def get_item(item_id: int) -> ResponseReturnValue:
    item = get_catalog().get_item(item_id)
    if item is None:
        abort(404, f"Item {item_id} not found")
    return jsonify(item)


@app.put("/items/<int:item_id>")
def update_item(item_id: int) -> ResponseReturnValue:
    item = get_catalog().update_item(item_id, parse_item(request.get_json(silent=True)))
    if item is None:
        abort(404, f"Item {item_id} not found")
    return jsonify(item)


@app.delete("/items/<int:item_id>")
def delete_item(item_id: int) -> ResponseReturnValue:
    if not get_catalog().delete_item(item_id):
        abort(404, f"Item {item_id} not found")
    return "", 204


@app.cli.command("add-user")
@click.argument("username")
@click.password_option()
def add_user(username: str, password: str) -> None:
    """Create a user or change the password of an existing one (file or sqlite storage)."""
    match app.config["STORAGE"]:
        case "file":
            FileUserStore(USERS_FILE).save(username, password)
        case "sqlite":
            with closing(connect(DATABASE)) as connection:
                UserStore(connection).save(username, password)
        case _:
            message = "Dictionary users come from CATALOG_USERNAME and CATALOG_PASSWORD"
            raise click.ClickException(message)
    click.echo(f"User {username} saved to the {app.config['STORAGE']} storage.")


if __name__ == "__main__":
    app.run(port=8000)
