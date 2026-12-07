# Lab 5. Continuous Integration with GitHub Actions

[![CI](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml/badge.svg)](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml) [![coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/bury7/Network_Programming_Labs/badges/lab_5.json&label=coverage)](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml)

Image: [ghcr.io/bury7/network_programming_labs](https://github.com/bury7/Network_Programming_Labs/pkgs/container/network_programming_labs)

A small Flask network tools API with a CI pipeline that tests every change, rejects code with coverage below 90% and publishes a Docker image to GitHub Container Registry.

## Goal

Build a CI pipeline in GitHub Actions for a web application: on every push run the unit tests, stop the pipeline when coverage drops below 90% and publish a Docker image to a registry.

## Tasks

Create `.github/workflows/ci.yml` with two jobs, `test` and `docker`; `docker` runs only after `test` succeeds. Requirements:

1. **Triggers:** push to `main` and manual start (`workflow_dispatch`).
2. **Code:** checked out with `actions/checkout`.
3. **Python:** installed with `actions/setup-python` with pip dependency caching.
4. **Unit tests:** run with `pytest`; any failed test stops the pipeline.
5. **Coverage:** measured with `pytest-cov`; below 90% the step fails and GitHub shows an annotation with the actual percentage. The threshold is set by one variable.
6. **Reports:** `coverage.xml` and `junit.xml` are stored as artifacts, the coverage table goes to the Job Summary.
7. **Docker image:** built from the `Dockerfile` with Buildx and a layer cache.
8. **Publishing:** to `ghcr.io/<owner>/<repo>` only for pushes and tags; a pull request only builds the image.
9. **Image tags:** `sha-<short hash>` for every build, `main` and `latest` for the main branch, the version (`1.0.0`) for a git tag.
10. **Security:** no passwords in YAML; GHCR uses the built-in `GITHUB_TOKEN` with minimal permissions.

To show: a green run, a run that is red because of coverage, a run that is red because of a failed test, a `v1.0.0` tag, the package in GHCR with the `latest` and `1.0.0` tags, and a branch protection rule that requires the `Tests & coverage` check.

## Project structure

| File | Purpose |
|---|---|
| [app/\_\_init\_\_.py](app/__init__.py) | `create_app()` factory used by the tests and by gunicorn |
| [app/routes.py](app/routes.py) | Blueprint with the routes |
| [tests/conftest.py](tests/conftest.py) | `client` fixture |
| [tests/test_routes.py](tests/test_routes.py) | 27 unit tests, 100% line and branch coverage |
| [Dockerfile](Dockerfile) | `python:3.13-slim`, dependencies layer first, gunicorn on port 8000, non-root user |
| [.dockerignore](.dockerignore) | Keeps tests, caches and reports out of the image |
| [pyproject.toml](pyproject.toml) | pytest and coverage settings (`source = ["app"]`, `branch = true`), ruff target 3.13 |
| [requirements.txt](requirements.txt) | Flask and gunicorn (the only packages in the image) |
| [requirements-dev.txt](requirements-dev.txt) | Adds pytest and pytest-cov |
| [patches/](patches) | The `/api/stats` route and its tests, used for the pull request demo |
| [../.github/workflows/ci.yml](../.github/workflows/ci.yml) | The CI pipeline (GitHub reads workflows only from the repository root) |

## Progress

### The application

A self-contained Flask project built with the standard `ipaddress` module; it does not depend on the other labs.

| Route | Answer |
|---|---|
| `GET /` | Service name and the list of endpoints |
| `GET /health` | `{"status": "ok"}` |
| `GET /api/subnet?cidr=192.168.1.0/24` | Network, broadcast, netmask, prefix, address and host counts, first and last host; `400` if invalid |
| `GET /api/ip?address=8.8.8.8` | Version and the private, global, loopback and multicast flags; `400` if invalid |
| `GET /api/stats?v=1&v=2&v=3` | Count, mean, min, max and sample variance of the values; `400` without values or for NaN and infinite values |

Local check:

```bash
cd lab_5
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest --cov --cov-report=term-missing
coverage report --fail-under=90   # exit code 2 if coverage is below 90%
```

Run the app:

```bash
flask --app app:create_app run
curl "http://localhost:5000/api/subnet?cidr=192.168.1.0/24"
```

In Docker:

```bash
cd lab_5
docker build -t network-tools .
docker run --rm -p 8000:8000 network-tools
curl http://localhost:8000/health   # {"status":"ok"}
```

### The workflow

[ci.yml](../.github/workflows/ci.yml) lives in the repository root, so a push to `main` runs it only for changes in `lab_5/` and in `ci.yml`. Pull requests always run it, because `main` requires the `Tests & coverage` check. GitHub does not evaluate path filters for tag pushes, so `v*` tags always run it.

Besides the two jobs from the task, the workflow has two more:
- `labs-tests` runs the tests of Lab 3 and Practical work 1 from the root project;
- `badges` (only on `main`) writes the coverage of Lab 3, Practical work 1 and Lab 5 as shields.io JSON to the `badges` branch, so the README badges update without commits to `main`.

On pull requests, [pytest-coverage-comment](https://github.com/marketplace/actions/pytest-coverage-comment) posts a coverage table for every project as a comment.

- job `test` (`Tests & coverage`), working directory `lab_5`: checkout, Python 3.13 with pip cache, `pytest` with coverage and `junit.xml`, then `coverage report --format=total` is compared with `COVERAGE_MIN: 90`; below it, `::error title=Insufficient coverage::` creates the annotation and the step exits with `1`. The coverage table goes to `$GITHUB_STEP_SUMMARY`, and both reports are uploaded as the `test-reports` artifact even when a step fails (`if: always()`);
- job `docker` (`Build & push image`), `needs: test`: `docker/metadata-action` builds the tags, Buildx builds the image from `lab_5` with the `type=gha` cache, and `docker/login-action` with `GITHUB_TOKEN` and `docker/build-push-action` push it only when the event is not a pull request. Only this job gets `packages: write`.

### Pipeline runs

| Run | Event | Result |
|---|---|---|
| [47800621963](https://github.com/bury7/Network_Programming_Labs/actions/runs/47800621963) | manual start on `main` | Green: tests pass, the image is pushed |
| [47801417250](https://github.com/bury7/Network_Programming_Labs/actions/runs/47801417250) | [pull request #1](https://github.com/bury7/Network_Programming_Labs/pull/1): the `/api/stats` route from [stats-route.patch](patches/stats-route.patch) without tests | **Red because of coverage:** the step `Check coverage >= 90%` fails with the annotation `Insufficient coverage: Coverage 78% is below the threshold 90%`, the `docker` job is skipped |
| [47801532222](https://github.com/bury7/Network_Programming_Labs/actions/runs/47801532222) | the tests from [stats-tests.patch](patches/stats-tests.patch) pushed to the pull request | Green: the image is built but not pushed |
| [47801733884](https://github.com/bury7/Network_Programming_Labs/actions/runs/47801733884) | a broken test pushed to the pull request (3 hosts expected in a `/30` network instead of 2) | **Red because of a test:** `Run unit tests` fails, the coverage check is skipped, the `test-reports` artifact is still uploaded |
| [47801831287](https://github.com/bury7/Network_Programming_Labs/actions/runs/47801831287) | the broken test reverted | Green; the pull request is merged into `main` |
| [47802037615](https://github.com/bury7/Network_Programming_Labs/actions/runs/47802037615) | push to `main` after the merge | Green: the image is pushed with the tags `main`, `latest` and `sha-…` |
| [47802187061](https://github.com/bury7/Network_Programming_Labs/actions/runs/47802187061) | tag `v1.0.0` | Green: the image is pushed with the tags `1.0.0`, `latest` and `sha-e346720` |

### Image in GHCR

The image is published at [ghcr.io/bury7/network_programming_labs](https://github.com/bury7/Network_Programming_Labs/pkgs/container/network_programming_labs) with the tags `latest` and `1.0.0`:

```bash
docker pull ghcr.io/bury7/network_programming_labs:latest
docker run --rm -p 8000:8000 ghcr.io/bury7/network_programming_labs:latest
curl http://localhost:8000/health
```

### Branch protection

A ruleset on `main` requires the `Tests & coverage` check, so a pull request with failing tests or coverage below 90% cannot be merged.

## Conclusions

The pipeline stops a change before it reaches the registry in two ways: a failed test stops the `test` job at once, and coverage below the threshold fails the next step with a visible annotation. Because `docker` needs `test`, a broken change never produces an image, and pull requests only build the image to check the Dockerfile. The threshold is one variable, the reports stay available as artifacts even for failed runs, and publishing uses the short-lived `GITHUB_TOKEN` instead of stored passwords.
