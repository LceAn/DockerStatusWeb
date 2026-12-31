# DockerStatusWeb

> A lightweight Flask dashboard for local host resources and Docker container usage.

[![CI](https://github.com/LceAn/DockerStatusWeb/actions/workflows/test.yml/badge.svg)](https://github.com/LceAn/DockerStatusWeb/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-3776ab.svg)

English · [简体中文](README.zh-CN.md)

A single-page Flask web app that shows what is happening on one machine: summary metrics for the host (CPU, memory, disk, network, collected with psutil) and one expandable row per Docker container (CPU, memory, network IO and traffic, read from the Docker Engine HTTP API). `v0.0.2/` is the maintained version; `v0.0.1/` is an early prototype kept for comparison.

Each container includes `state`. Inactive containers keep their mounts and display a dash for unavailable metrics. An unnamed container uses its short ID. The legacy `network_*_rate` fields report cumulative KiB, as labeled on the dashboard. Expand a row to inspect mount destinations. Use Refresh to retry a failed request.

![Dashboard with example data](docs/dashboard.png)

## Refresh and failure handling

Choose manual refresh (default) or 5, 15, 30 or 60 seconds. The next interval starts after both requests settle. Automatic refresh pauses in hidden tabs. Host and container data are independent. A failed refresh leaves the prior sample visible with a warning.

Each process shares successful snapshots for two seconds. `stats_status` reports `ok`, `inactive` or `unavailable`. `mounts_available` distinguishes no mounts from missing data. The listing keeps Docker’s order even when samples finish out of order.

## Features

- Host snapshot from psutil: CPU usage and logical CPU count, memory used / total in MB and percent, disk usage of `/` in GB and percent, network IO and cumulative traffic.
- One row per Docker container, including stopped containers (`/containers/json?all=true`), with CPU usage, memory usage / limit and percent, network counters, traffic totals and the container's mounts.
- All settings come from environment variables: Docker API URL, request timeout, Flask host, port and debug flag.
- Each Docker API request has a timeout and validates its HTTP status; when the Docker API is unreachable, `/api/containers` returns HTTP 503 with a structured JSON error instead of an unhandled 500.
- Search names and IDs, filter by state or collection errors, and sort by name, CPU, memory or received traffic.
- Unit tests mock the Docker API and use the Flask test client, so no Docker daemon is needed to run them.

## Quick Start

Requires Python 3.8+ and a reachable Docker Engine HTTP API (the default expects `http://127.0.0.1:2375`). Python dependencies are listed in `v0.0.2/requirements.txt`: `Flask>=3.0,<4`, `psutil>=5.9,<8`, `requests>=2.31,<3`.

```bash
git clone https://github.com/LceAn/DockerStatusWeb.git
cd DockerStatusWeb/v0.0.2
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
DOCKER_API_URL=http://127.0.0.1:2375 python manager.py
```

Open `http://127.0.0.1:5000` in a browser. Run `manager.py` from inside `v0.0.2/`, because it imports the local `app` package. Configuring the Docker daemon to expose its HTTP API is outside this repository; point `DOCKER_API_URL` at whichever endpoint you already run.

## Usage

### Versions

| Directory | Status | Notes |
| --- | --- | --- |
| `v0.0.2/` | current | Packaged Flask app, environment configuration, timeouts, structured 503, unit tests |
| `v0.0.1/` | prototype | Single-file `main.py`, hardcoded `http://localhost:2375`, `debug=True`, no request timeouts or 503 handling, no own `requirements.txt` |

Use `v0.0.2/`. The `v0.0.1/` directory is kept only as a reference to the first implementation.

### Configuration

| Environment variable | Default | Description |
| --- | --- | --- |
| `DOCKER_API_URL` | `http://127.0.0.1:2375` | Base URL of the Docker Engine HTTP API; a trailing slash is stripped |
| `DOCKER_STATS_WORKERS` | `4` | Concurrent samples per process, 1–12. Set to 1 for serial sampling. |
| `DOCKER_API_TIMEOUT` | `5` | Timeout in seconds for each Docker API request |
| `FLASK_HOST` | `127.0.0.1` | Web server listen address |
| `FLASK_PORT` | `5000` | Web server listen port |
| `FLASK_DEBUG` | `false` | Enable Flask debug mode; `1`, `true` or `yes` (case-insensitive) turn it on |

The Docker settings are read from the environment when `app.config` is imported and the Flask settings when `manager.py` starts, so export them before launching.

### Routes

| Method | Path | Response |
| --- | --- | --- |
| `GET` | `/` | Dashboard page |
| `GET` | `/api/localhost` | Host snapshot as a JSON object |
| `GET` | `/api/containers` | JSON array with one entry per container; HTTP 503 with `{"error": "docker_api_unavailable", "message": ...}` when the Docker API cannot be reached |

The dashboard and JSON API are read-only; no route starts, stops or removes containers. Page titles and labels are currently in Chinese, while JSON keys are in English.

### Response fields

Host and container objects share these keys: `id`, `name`, `cpu_usage` (percent), `cpu_limit`, `memory_usage` (MB), `memory_limit` (MB), `memory_usage_percent`, `volume_usage`, `volume_limit`, `volume_usage_percent`, `network_rx_rate`, `network_tx_rate`, `rx_bytes` and `tx_bytes` (GB). Container entries also include `volumes`, the `Mounts` array from the list or, for older engines, `/containers/<id>/json`.

Two details of `v0.0.2` to be aware of:

- `volume_usage`, `volume_limit` and `volume_usage_percent` are placeholders (fixed at 0, 1 and 0); the actual mount list is passed through in `volumes`.
- The network values are derived from the container's cumulative byte counters divided by 1024 (GB for totals), not from a time-window rate calculation.

### Security

- The Docker Engine API on TCP port 2375 is plaintext and has no authentication. Do not expose it to the public internet; keep it on loopback or a controlled network, or behind an authenticated proxy.
- The dashboard itself has no authentication or access control. Keep `FLASK_HOST` on `127.0.0.1` (the default) or place it behind an authenticating reverse proxy.

## Project Structure

```
DockerStatusWeb/
├── v0.0.2/                        # current version
│   ├── manager.py                 # entry point: app.run() with env config
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py            # initapp(): create the Flask app and register routes
│   │   ├── config.py              # DOCKER_API_URL, DOCKER_API_TIMEOUT
│   │   ├── models/model.py        # get_localhost_info(), get_container_info()
│   │   ├── views/main.py          # routes
│   │   └── templates/index.html   # dashboard page
│   └── tests/                     # unittest suite
├── v0.0.1/                        # early prototype, reference only
│   ├── main.py
│   └── templates/index.html
├── CHANGELOG.md
└── ROADMAP.md
```

## Testing

```bash
cd v0.0.2
python -m compileall -q app manager.py tests
python -m unittest discover -s tests -v
```

The tests cover container stats parsing with a mocked session (including timeout and status validation), the missing-CPU-stats fallback, and the structured 503 response from `/api/containers`. CI installs `v0.0.2/requirements.txt` and runs the same commands on Python 3.11.

## Documentation

- [CHANGELOG.md](CHANGELOG.md) — release history
- [ROADMAP.md](ROADMAP.md) — planned changes

## License

MIT — see [LICENSE](LICENSE).
