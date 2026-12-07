# Network Programming Labs

[![CI](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml/badge.svg)](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml)

Laboratory works for the Network Programming course: HTTP clients and public APIs, web servers with Flask, REST API design, the Socket API, unit testing with pytest and continuous integration with GitHub Actions.

| Lab | Topic | Tools | Result |
|---|---|---|---|
| [Lab 1](lab_1) | HTTP requests and public APIs | Postman, `requests`, matplotlib, Telethon, python-telegram-bot | NBU exchange rates for the last week, a chart, a Telegram client and a bot with `menu`, `scream` and `whisper` |
| [Lab 2](lab_2) | HTTP server | Flask, SQLite | Servers that answer by URL parameters and the `Content-Type` header, return live NBU rates and store POST data in a file and SQLite |
| [Lab 3](lab_3) | REST API design | Flask, SQLite, Postman, `requests` | A product catalog API with HTTP Basic authentication, a Postman collection and a command-line client |
| [Lab 4](lab_4) | Socket API | `socket` | TCP echo server and client, a server that serves clients one after another, text file transfer |
| [Practical work 1](pz_1) | Unit testing | pytest, pytest-cov | 56 tests for the Lab 4 package with 100% coverage and an HTML report |
| [Lab 5](lab_5) | Continuous Integration | GitHub Actions, Docker, GHCR, pytest-cov | A Flask API tested on every change, with a 90% coverage gate and an image published to GHCR |

Each lab folder has its own README with the goal, the tasks, the project structure, the progress of the work and the outputs.

## Repository layout

```text
.
├── .github/workflows/ci.yml   # CI pipeline of Lab 5
├── lab_1/                     # NBU rates, chart, Telegram client and bot
├── lab_2/                     # Flask servers
├── lab_3/                     # REST API, Postman collection, client
├── lab_4/                     # socket servers and clients
├── lab_5/                     # Flask API, Dockerfile, tests
├── pz_1/                      # tests for lab_4
└── pyproject.toml             # uv project, ruff, pytest and coverage settings
```

## Quick start

```bash
uv sync
cp -n .env.example .env       # then fill in the Telegram keys for Lab 1

uv run python -m lab_1.rates  # Lab 1
uv run python -m lab_2.hello  # Lab 2, http://127.0.0.1:8000
uv run python -m lab_3.app    # Lab 3, http://127.0.0.1:8000
uv run python -m lab_4.echo_server

uv run pytest --cov=lab_4     # Practical work 1
cd lab_5 && pip install -r requirements-dev.txt && pytest --cov   # Lab 5
```

No passwords, tokens or sessions are stored in the repository: the Telegram keys and the bot token live in `.env`, the Telethon login in `lab_1/telegram.session`, and the databases in `*.db` files, all ignored by Git. The CI pipeline publishes to GHCR with the built-in `GITHUB_TOKEN`.
