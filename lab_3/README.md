# Lab 3. REST API design

[![CI](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml/badge.svg)](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml) [![coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/bury7/Network_Programming_Labs/badges/lab_3.json&label=coverage)](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml)

A Flask REST API for a shop's product catalog with HTTP Basic authentication, SQLite storage, a Postman collection and a `requests` client.

## Goal

Learn to design and build a REST API with a Python web framework: endpoints for a collection and for a single resource, the four HTTP methods, JSON requests and responses, HTTP Basic authentication, and testing the API with Postman and with a client written in Python.

## Tasks

1. Create a web service that stores a product catalog. Every product is described by at least 3 parameters (for example ID, price, size, weight, color).
2. Implement 2 endpoints: `/items` for operations on the whole catalog and `/items/<id>` for a single product (`POST` is not needed there).
3. Support HTTP Basic authentication with the users stored in a dictionary (easy), a file (medium) or an SQLite database (hard).
4. Handle `GET` (read), `POST` (create), `PUT` (update) and `DELETE` (delete), with JSON requests and responses.
5. Store the catalog in a dictionary (easy), a file (medium) or an SQLite database (hard).
6. Test the web service with Postman (easy).
7. Write a client with the `requests` library that reads the catalog and adds, updates and deletes products (medium).

References:
- https://pythonbasics.org/flask-rest-api/
- https://blog.miguelgrinberg.com/post/designing-a-restful-api-with-python-and-flask
- https://medium.com/@dennisivy/flask-restful-crud-api-c13c7d82c6e5

## Project structure

| File | Purpose |
|---|---|
| [app.py](app.py) | Flask routes, Basic Auth, input validation and the `add-user` command |
| [storage.py](storage.py) | Users and catalog storage in three variants: dictionaries, JSON files and SQLite |
| [tests/](tests) | pytest tests for every storage and for the API with each of them |
| [catalog.postman_collection.json](catalog.postman_collection.json) | Postman requests and checks for every endpoint |
| [client.py](client.py) | Command-line client built on `requests` |
| [evidence/run-output.txt](evidence/run-output.txt) | The Postman collection run and the client output against the same server |
| [evidence/storages.txt](evidence/storages.txt) | The Postman collection and the client against each storage: dictionary, file and SQLite |

## Progress

Run every command from the repository root. Install the dependencies once and create `.env` from the template (`-n` keeps an existing `.env`):

```bash
uv sync
cp -n .env.example .env
```

### Tasks 1–5. REST API, authentication and storage

Every product has an `id`, `name`, `price` and `color`. Passwords are always stored as hashes.

The users and the catalog can be stored in all three ways from the task. The `CATALOG_STORAGE` environment variable picks one, and the API works the same with each:

| `CATALOG_STORAGE` | Level | Users | Catalog |
|---|---|---|---|
| `memory` | Easy | Dictionary inside the program, filled from `CATALOG_USERNAME` and `CATALOG_PASSWORD` | Dictionary inside the program, empty after a restart |
| `file` | Medium | `lab_3/users.json` | `lab_3/catalog.json` |
| `sqlite` (default) | Hard | Table `users` in `lab_3/catalog.db` | Table `items` in `lab_3/catalog.db` |

The JSON files and the database are ignored by Git.

| Method   | Endpoint      | Action                                 | Success          |
|----------|---------------|----------------------------------------|------------------|
| `GET`    | `/items`      | List all products                      | `200 OK`         |
| `POST`   | `/items`      | Create a product                       | `201 Created`    |
| `PUT`    | `/items`      | Replace the whole catalog with a list  | `200 OK`         |
| `DELETE` | `/items`      | Delete all products                    | `204 No Content` |
| `GET`    | `/items/<id>` | Get a product                          | `200 OK`         |
| `PUT`    | `/items/<id>` | Update a product                       | `200 OK`         |
| `DELETE` | `/items/<id>` | Delete a product                       | `204 No Content` |

`POST` and `PUT` take a product as JSON with all three fields, for example `{"name": "T-shirt", "price": 499.99, "color": "black"}`. Errors come back as JSON, for example `{"error": "Item 42 not found"}`. A request without valid credentials gets `401 Unauthorized`.

1. Create a user. The command asks for the password twice; running it again for the same user changes the password. It works for the `file` and `sqlite` storage; the `memory` storage takes its user from `CATALOG_USERNAME` and `CATALOG_PASSWORD`.
   ```bash
   uv run flask --app lab_3.app add-user admin
   CATALOG_STORAGE=file uv run flask --app lab_3.app add-user admin
   ```
2. Start the server on http://127.0.0.1:8000 and leave it running:
   ```bash
   uv run python -m lab_3.app                          # SQLite
   CATALOG_STORAGE=file uv run python -m lab_3.app     # JSON files
   CATALOG_STORAGE=memory uv run python -m lab_3.app   # dictionaries
   ```
3. Try it with curl:
   ```bash
   curl -u admin:password http://127.0.0.1:8000/items
   curl -u admin:password -H "Content-Type: application/json" \
        --data '{"name": "T-shirt", "price": 499.99, "color": "black"}' http://127.0.0.1:8000/items
   ```

4. Run the tests for all three storages:
   ```bash
   uv run pytest lab_3
   ```

The same Postman collection and client were run against each storage, saved in [storages.txt](evidence/storages.txt). With the file storage the products end up in `catalog.json`:

```text
$ cat lab_3/catalog.json
{
  "next_id": 6,
  "items": [
    {
      "id": 4,
      "name": "T-shirt",
      "price": 499.99,
      "color": "black"
    },
```

With the dictionary storage the catalog is empty again after a restart:

```text
The server was stopped and started again with the same storage:

$ uv run python -m lab_3.client list
Catalog is empty.
```

### Task 6. Postman

Import `lab_3/catalog.postman_collection.json` in Postman (**Import** → choose the file), open the collection's **Variables** tab, set `username` and `password` to your user and save. Then **⋯ → Run collection → Run Product catalog**. The collection goes through every endpoint in order and checks status codes and bodies, including validation errors, a deleted item and a request without credentials.

The Postman collection run from the command line, saved in [run-output.txt](evidence/run-output.txt), passes all checks:

```text
→ Create invalid item
  POST http://127.0.0.1:8000/items [400 BAD REQUEST, 230B, 68ms]
  ✓  Status code is 400
  ✓  Error is returned

→ List items without credentials
  GET http://127.0.0.1:8000/items [401 UNAUTHORIZED, 267B, 3ms]
  ✓  Status code is 401
  ✓  Basic auth is requested
```

```text
│                requests │               10 │                0 │
│              assertions │               18 │                0 │
```

### Task 7. Client

Put the same user into `.env` as `CATALOG_USERNAME` and `CATALOG_PASSWORD`, then in a second terminal:

```bash
uv run python -m lab_3.client list
uv run python -m lab_3.client add T-shirt 499.99 black
uv run python -m lab_3.client get 1
uv run python -m lab_3.client update 1 T-shirt 399.99 white
uv run python -m lab_3.client delete 1
```

From [run-output.txt](evidence/run-output.txt):

```text
$ uv run python -m lab_3.client update 7 T-shirt 399.99 white
  ID  Name                          Price  Color
   7  T-shirt                      399.99  white

$ uv run python -m lab_3.client delete 7
Item 7 deleted.

$ uv run python -m lab_3.client get 7
Error 404: Item 7 not found
```

## Conclusions

The web service implements every level of the storage tasks: users and the catalog can be kept in dictionaries, in JSON files or in SQLite, chosen with one setting, and the Postman collection passes against each of them. Passwords are hashed, and every endpoint answers in JSON with proper status codes. The Postman collection checks all endpoints, including errors and a request without credentials, and passes all 18 assertions. The `requests` client shows that the same API is easy to use from Python code.
