# Practical work 1. Unit testing with pytest

[![CI](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml/badge.svg)](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml) [![coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/bury7/Network_Programming_Labs/badges/pz_1.json&label=coverage)](https://github.com/bury7/Network_Programming_Labs/actions/workflows/ci.yml)

Unit tests with `pytest` and `pytest-cov` for the socket clients and servers from [Lab 4](../lab_4).

## Goal

Learn to write unit tests with `pytest`, measure test coverage with `pytest-cov` and build an HTML coverage report.

## Tasks

1. Install `pytest` and `pytest-cov`.
2. Write unit tests for a program with at least 3 functions or methods, in files named `test_<program name>.py`.
3. Give every function or method at least 2 tests.
4. Reach at least 85% coverage, checked with `pytest --cov=<program name>`.
5. Generate an HTML coverage report with `pytest --cov=<program name> --cov-report html`.
6. Upload the program and its tests to a personal GitHub repository.

## Project structure

| File | Module under test | Tests | What is checked |
|---|---|---|---|
| [test_tcp_server.py](test_tcp_server.py) | `tcp_server` (`TcpServer`) | 11 | Abstract base, settings, timeouts, closing connections, serving in order, surviving connection and unexpected errors, Ctrl+C |
| [test_echo_server.py](test_echo_server.py) | `echo_server` (`EchoServer.handle`) | 4 | Echoes text, messages longer than the buffer, empty messages, log line |
| [test_echo_client.py](test_echo_client.py) | `echo_client` | 8 | `echo` reply and refused connection, `parse_args` defaults and options, `main` output and errors |
| [test_file_server.py](test_file_server.py) | `file_server` (`FileServer`) | 25 | `is_text`, settings, saved files, path stripping, invalid names and sizes, truncated and binary files, failed saves, replies, `run` |
| [test_file_client.py](test_file_client.py) | `file_client` | 11 | `send_file` upload and error reply, `parse_args`, `main` for success, rejected, missing, too large and unreachable cases |
| [helpers.py](helpers.py) | — | — | Shared socket helpers |
| [evidence/coverage.txt](evidence/coverage.txt) | — | — | Output of the test run with the coverage report |

## Progress

### Tests

Every module of the `lab_4` package has its own `test_<module>.py`. The tests talk to the code over real sockets: `socket.socketpair` for a single connection, and a server running in a background thread for the clients. Uploads go to a temporary directory. Every function and method has at least two tests.

Run every command from the repository root. Install the dependencies once:

```bash
uv sync
```

### Coverage

```bash
uv run pytest --cov=lab_4
```

The run fails if coverage drops below 85%. All 59 tests pass, and coverage of the whole `lab_4` package is 100% (lines and branches). From [coverage.txt](evidence/coverage.txt):

```text
Name                   Stmts   Miss Branch BrPart  Cover   Missing
------------------------------------------------------------------
lab_4/__init__.py          0      0      0      0   100%
lab_4/echo_client.py      26      0      0      0   100%
lab_4/echo_server.py      11      0      2      0   100%
lab_4/file_client.py      36      0      8      0   100%
lab_4/file_server.py      46      0      8      0   100%
lab_4/tcp_server.py       30      0      0      0   100%
------------------------------------------------------------------
TOTAL                    149      0     18      0   100%
Coverage HTML written to dir htmlcov
Required test coverage of 85.0% reached. Total coverage: 100.00%
```

### HTML report

```bash
uv run pytest --cov=lab_4 --cov-report html
```

The report is written to `htmlcov/index.html` (ignored by Git) and opens in a browser.

## Conclusions

The socket code is tested over real connections instead of mocks, so the tests check the actual protocol: messages longer than the buffer, closed connections, timeouts and invalid input. Coverage of 100% with the 85% threshold set in the configuration means a change that removes tests or adds untested code fails the run, and the HTML report shows exactly which lines and branches a new test still has to reach.
