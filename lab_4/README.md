# Lab 4. Socket API for network applications

TCP servers and clients built with the Python socket API: an echo server that serves clients one after another, and a text file transfer.

## Goal

Learn to build network applications on top of the Python socket API: open a listening socket, accept connections, send and receive data over TCP, and define a simple application protocol for a file transfer.

## Tasks

1. Develop an echo server that accepts a connection from a client and sends the received data back. Server example: https://docs.python.org/3/library/socket.html#example
2. Develop an echo client that connects to the server, sends string data and receives the response. Client example: https://docs.python.org/3/library/socket.html#example
3. Modify the server from task 1 so that it runs continuously and handles requests from many clients one after another. Test it by running the client several times.
4. Develop a TCP server that receives a text file from a client and saves it locally on the server side.
5. Develop a TCP client that sends any text file to the server.

## Project structure

| File | Task | Purpose |
|---|---|---|
| [tcp_server.py](tcp_server.py) | 1, 3 | `TcpServer` base class: accept loop, timeouts, Ctrl+C handling |
| [echo_server.py](echo_server.py) | 1, 3 | `EchoServer` on `127.0.0.1:50007`: echoes data back, serves clients one after another |
| [echo_client.py](echo_client.py) | 2 | Sends a string and prints the reply |
| [file_server.py](file_server.py) | 4 | `FileServer` on `127.0.0.1:50008`: saves received text files to `lab_4/received/` |
| [file_client.py](file_client.py) | 5 | Sends a text file and prints the server reply |
| [evidence/run-output.txt](evidence/run-output.txt) | — | Echo and file transfer runs with the logs of both servers |

## Progress

Run every command from the repository root. Install the dependencies once:

```bash
uv sync
```

Each server runs until you stop it with Ctrl+C, so start it in one terminal and run the client in another. Both clients take `--host` and `--port` to reach a server on another address, for example `uv run python -m lab_4.echo_client "Hi" --host 192.168.0.10 --port 50007`.

Both servers inherit from `TcpServer`, which serves clients one after another, gives each a 30-second timeout and keeps running when a client misbehaves. A subclass only defines how to `handle` one connection.

### Tasks 1–3. Echo server and client

```bash
uv run python -m lab_4.echo_server
```

```bash
uv run python -m lab_4.echo_client "Hello, server"
uv run python -m lab_4.echo_client "One more message"
```

Three clients in a row are served by the same server process ([run-output.txt](evidence/run-output.txt)):

```text
$ uv run python -m lab_4.echo_client "Hello, server"
Sent:     Hello, server
Received: Hello, server
```

```text
Echo server is listening on 127.0.0.1:50007, press Ctrl+C to stop
Connected by 127.0.0.1:55250
Connected by 127.0.0.1:55264
Connected by 127.0.0.1:35200
```

### Tasks 4–5. File transfer

The file client sends a short header followed by the file content:

```text
<file name>\n
<size in bytes>\n
<content>
```

The server answers with one line, `OK <file name>` or `ERROR <reason>`. It keeps only the base name of the file, so a client cannot write outside `lab_4/received/`. Files must be UTF-8 text and at most 10 MiB.

```bash
uv run python -m lab_4.file_server
```

```bash
uv run python -m lab_4.file_client lab_4/README.md
```

From [run-output.txt](evidence/run-output.txt):

```text
$ uv run python -m lab_4.file_client lab_4/README.md
Server replied: OK README.md

$ cmp lab_4/README.md lab_4/received/README.md && echo "The saved file is identical to the sent one."
The saved file is identical to the sent one.

$ uv run python -m lab_4.file_client pyproject.toml.missing
File not found: pyproject.toml.missing
```

## Conclusions

All five tasks are done with the plain `socket` module. A shared `TcpServer` base class keeps the accept loop, timeouts and error handling in one place, so the echo and file servers only define how to handle one connection. The file transfer uses a small header with the name and size, which lets the server read exactly the sent content, reject invalid files and never write outside its folder. The tests for this package are in [pz_1](../pz_1).
