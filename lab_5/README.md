# Task for Lab 5

CI with GitHub Actions.

Build a CI pipeline in GitHub Actions for a web application. On every push to the repository the pipeline runs the tests, rejects code with coverage below 90% and publishes a Docker image to a registry.

The repository has a web application with pytest unit tests. Create `.github/workflows/ci.yml` with two jobs, `test` and `docker`. The `docker` job runs only after `test` succeeds. Requirements:
- **Triggers.** The pipeline runs on push to `main` and manually (`workflow_dispatch`).
- **Code.** Checked out with `actions/checkout`.
- **Python.** Installed with `actions/setup-python` with pip dependency caching.
- **Unit tests.** Run with `pytest`; any failed test stops the pipeline.
- **Coverage.** Measured with `pytest-cov`. Below 90% the step fails and GitHub shows an annotation with the actual percentage. The threshold is set by one variable.
- **Reports.** `coverage.xml` and `junit.xml` are stored as artifacts, the coverage table goes to the Job Summary.
- **Docker image.** Built from the `Dockerfile` with Buildx and a layer cache.
- **Publishing.** The image is published to `ghcr.io/<owner>/<repo>` only for pushes and tags. A pull request only builds the image.
- **Image tags.** `sha-<short hash>` for every build, `main` and `latest` for the main branch, the version (`1.0.0`) for a git tag.
- **Security.** No passwords in YAML: GHCR uses the built-in `GITHUB_TOKEN` with minimal permissions.

Steps to show: a green run, a run that is red because of coverage and a run that is red because of a failed test. Then a `v1.0.0` tag, the package in GHCR with the `latest` and `1.0.0` tags, and a branch protection rule that requires the `Tests & coverage` check.

## Solution

A self-contained Flask project, a small network tools API built with the standard `ipaddress` module. It does not depend on the other labs.

| Path                                                       | What it does                                                                         |
|------------------------------------------------------------|--------------------------------------------------------------------------------------|
| [app/\_\_init\_\_.py](app/__init__.py)                     | `create_app()` factory used by the tests and by gunicorn                             |
| [app/routes.py](app/routes.py)                             | Blueprint with the routes                                                            |
| [tests/conftest.py](tests/conftest.py)                     | `client` fixture                                                                     |
| [tests/test_routes.py](tests/test_routes.py)               | 21 unit tests, 100% line and branch coverage                                         |
| [Dockerfile](Dockerfile)                                   | `python:3.13-slim`, dependencies layer first, gunicorn on port 8000, non-root user   |
| [.dockerignore](.dockerignore)                             | Keeps tests, caches and reports out of the image                                     |
| [pyproject.toml](pyproject.toml)                           | pytest and coverage settings (`source = ["app"]`, `branch = true`), ruff target 3.13 |
| [requirements.txt](requirements.txt)                       | Flask and gunicorn (the only packages in the image)                                  |
| [requirements-dev.txt](requirements-dev.txt)               | Adds pytest and pytest-cov                                                           |
| [patches/](patches)                                        | Untested `/api/stats` route and its tests for the pull request demo                  |
| [../.github/workflows/ci.yml](../.github/workflows/ci.yml) | The pipeline (GitHub reads workflows only from the repository root)                  |

Routes:

| Route                                         | Answer                                                                                         |
|-----------------------------------------------|------------------------------------------------------------------------------------------------|
| `GET /`                                       | Service name and the list of endpoints                                                         |
| `GET /health`                                 | `{"status": "ok"}`                                                                             |
| `GET /api/subnet?cidr=192.168.1.0/24`         | Network, broadcast, netmask, prefix, address and host counts, first and last host; 400 if bad  |
| `GET /api/ip?address=8.8.8.8`                 | Version and the private, global, loopback and multicast flags; 400 if bad                      |

The workflow lives in the repository root, so it runs only for changes in `lab_5/` and in `ci.yml` (push to `main` and pull requests). GitHub does not evaluate path filters for tag pushes, so `v*` tags always run it. `defaults.run.working-directory` is `lab_5` for the `test` job, and the image is built with `lab_5` as the context.

## How to run

### Locally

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

### In Docker

```bash
cd lab_5
docker build -t network-tools .
docker run --rm -p 8000:8000 network-tools
curl http://localhost:8000/health   # {"status":"ok"}
```

### From GHCR

```bash
docker pull ghcr.io/bury7/network_programming_labs:latest
docker run --rm -p 8000:8000 ghcr.io/bury7/network_programming_labs:latest
```

## Steps to finish on GitHub

Run all commands from the repository root. Open the Actions tab after each push.

1. **Green run.** `git push origin main`. Both jobs are green, the Job Summary has the coverage table, Packages shows the image with the `main`, `latest` and `sha-...` tags. If the package is private, make it public in Package settings, Danger Zone, Change visibility.
2. **Red run, coverage.**
   ```bash
   git switch -c feature/stats
   git apply lab_5/patches/stats-route.patch
   git commit -am "feat(lab_5): add stats route"
   git push -u origin feature/stats
   ```
   Open a pull request into `main`. Expected: `Run unit tests` is green, `Check coverage` is red with the annotation "Insufficient coverage" (78%), `docker` is skipped.
3. **Fix.** Add the tests and push to the same branch: `git apply lab_5/patches/stats-tests.patch && git commit -am "test(lab_5): cover stats route" && git push`. The pull request turns green, the image is only built, not published.
4. **Red run, test.** In `lab_5/tests/test_routes.py` change an expected value, for example `"hosts": 254` to `"hosts": 253` in `test_subnet_ok`, then `git commit -am "test(lab_5): break a test" && git push`. `Run unit tests` fails, the steps after it are skipped, the `test-reports` artifact is still uploaded. Revert with `git revert HEAD && git push` and merge the pull request.
5. **Release.** `git switch main && git pull && git tag v1.0.0 && git push origin v1.0.0`. Packages now has the `1.0.0` tag.
6. **Branch protection.** Settings, Rules (or Branches), add a rule for `main` and require the status check `Tests & coverage`.

Links for the report: the repository, the three runs (green, red by coverage, red by test), the package page in GHCR with the `latest` and `1.0.0` tags.
