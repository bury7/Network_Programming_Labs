# Lab 2. HTTP server with Flask

Flask servers that answer GET requests with text, JSON or XML, return live NBU rates and store POST data in a file and SQLite.

## Goal

Learn to build an HTTP server with a Python web framework: handle GET and POST requests, read URL parameters and request headers, call a public API from the server and store received data.

## Tasks

1. [Easy] Install a Python web framework (for example, Flask or Bottle) and start a web server on port 8000.
2. [Easy] Handle a GET request on the server and return the string "Hello World!".
3. [Easy-Medium] Handle a GET request with a path and URL parameters, for example `http://127.0.0.1:8000/currency?today&key=value`, and return a static exchange rate, for example "USD - 41,5". Read the parameters with `request.args.get()` in Flask or `request.query()` in Bottle.
4. [Medium] Depending on the `Content-Type` request header (`application/json` or `application/xml`), return a JSON or XML document; without the header, return plain text. Read the headers with `request.headers.get` in Flask or `request.get_header[]` in Bottle.
5. [Medium-Hard] Handle `GET http://127.0.0.1:8000/currency?<param>`, where `param` is `today` (the USD rate for today) or `yesterday` (the USD rate for the previous day). Request the rates dynamically from the NBU according to the API specification: https://bank.gov.ua/admin_uploads/article/Instr_API_KURS_VAL_data.pdf
6. [Hard] Handle a POST request with text data in the body and save the data on the server: to a file (easy) and to an SQLite3 database (hard).

References: [Flask tutorial](https://flask.palletsprojects.com/en/stable/quickstart/), [Bottle tutorial](https://bottlepy.org/docs/dev/tutorial.html).

## Project structure

All servers use Flask and listen on http://127.0.0.1:8000, so they run one at a time.

| File | Task | Purpose |
|---|---|---|
| [hello.py](hello.py) | 1–2 | `GET /` returns "Hello World!" |
| [currency_static.py](currency_static.py) | 3–4 | `GET /currency` returns a static rate as text, JSON or XML |
| [currency_nbu.py](currency_nbu.py) | 5 | `GET /currency?today` or `?yesterday` asks the NBU |
| [messages.py](messages.py) | 6 | `POST /messages` saves text to a file and SQLite |
| [evidence/run-output.txt](evidence/run-output.txt) | 1–6 | Every server with the curl requests and their answers |

## Progress

Every command runs from the repository root. The dependencies are installed once:

```bash
uv sync
```

A server is started in one terminal and requests are sent from another (curl or Postman). Ctrl+C stops the server. The outputs below are taken from [run-output.txt](evidence/run-output.txt).

### Tasks 1–2. Hello World

```bash
uv run python -m lab_2.hello
curl http://127.0.0.1:8000/
```

```text
Hello World!
```

### Tasks 3–4. Static rate, query parameters and headers

The `currency` parameter picks the currency (USD by default); other parameters such as `today` are accepted.

```bash
uv run python -m lab_2.currency_static
curl "http://127.0.0.1:8000/currency?today&key=value"
curl "http://127.0.0.1:8000/currency?today&currency=EUR"
```

The response format depends on the `Content-Type` request header:

| `Content-Type`     | Response                                                                   |
|--------------------|----------------------------------------------------------------------------|
| `application/json` | `{"currency": "USD", "rate": 41.5}`                                        |
| `application/xml`  | `<exchange_rate><currency>USD</currency><rate>41.5</rate></exchange_rate>` |
| missing or other   | `USD - 41,5`                                                               |

```bash
curl -H "Content-Type: application/json" "http://127.0.0.1:8000/currency?today"
curl -H "Content-Type: application/xml" "http://127.0.0.1:8000/currency?today"
```

```text
$ curl -s "http://127.0.0.1:8000/currency?today&key=value"
USD - 41,5

$ curl -s "http://127.0.0.1:8000/currency?today&currency=EUR"
EUR - 48,2

$ curl -s -H "Content-Type: application/json" "http://127.0.0.1:8000/currency?today"
{"currency":"USD","rate":41.5}

$ curl -s -H "Content-Type: application/xml" "http://127.0.0.1:8000/currency?today"
<?xml version='1.0' encoding='utf-8'?>
<exchange_rate><currency>USD</currency><rate>41.5</rate></exchange_rate>
```

### Task 5. Live NBU rate

Exactly one of `today` or `yesterday` is passed. The `Content-Type` header works as in task 4; without a parameter the server answers `400 Bad Request`.

```bash
uv run python -m lab_2.currency_nbu
curl "http://127.0.0.1:8000/currency?today"
curl -H "Content-Type: application/json" "http://127.0.0.1:8000/currency?yesterday"
```

```text
$ curl -s "http://127.0.0.1:8000/currency?today"
USD - 45,1116

$ curl -s -H "Content-Type: application/json" "http://127.0.0.1:8000/currency?yesterday"
{"currency":"USD","rate":45.3078}
```

### Task 6. POST and storage

The text is appended to `lab_2/messages.txt` and inserted into the `messages` table of `lab_2/messages.db`. The response contains the ID of the new row; an empty body gets `400 Bad Request`.

```bash
uv run python -m lab_2.messages
curl --data "Hello, server!" http://127.0.0.1:8000/messages
```

```text
$ curl -s --data "Hello, server!" http://127.0.0.1:8000/messages
{"id":1,"text":"Hello, server!"}

$ tail -1 lab_2/messages.txt
Hello, server!

$ sqlite3 lab_2/messages.db 'SELECT * FROM messages ORDER BY id DESC LIMIT 1;'
1|Hello, server!|2026-12-07 10:18:37
```

## Conclusions

Flask maps each URL and method to a function, and `request.args` and `request.headers` give the parameters and headers, so one endpoint can answer in text, JSON or XML. The server can itself be an HTTP client: the NBU rate is fetched on every request. POST data is kept in both a text file and SQLite, and invalid requests get a `400` answer instead of an error page with a traceback.
