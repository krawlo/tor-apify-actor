# Tor Network HTTP Fetcher (Apify Actor)

An Apify Actor written in Python that runs a local Tor client (`tor`) inside its Docker container and routes HTTP/HTTPS (and `.onion`) requests over the Tor network via SOCKS5, with optional circuit rotation (`NEWNYM`).

> **Note:** Apify containers do not grant kernel `NET_ADMIN` privileges, so a traditional OS-level VPN (WireGuard/OpenVPN) cannot run on Apify. This Actor provides Tor-routed HTTP fetching instead.

## Features
- Local Tor daemon bootstrapped automatically via `entrypoint.sh`
- `ClientOnly 1` Tor configuration with loopback-only SOCKS (`127.0.0.1:9050`) and ControlPort (`127.0.0.1:9051`)
- Exit IP verification via `https://check.torproject.org/api/ip` (saved to `TOR_STATUS` in Key-Value Store)
- Optional per-request circuit rotation using `stem` (`Signal.NEWNYM`)
- Strict Pydantic input/output validation and truncated response body protection

## Input Parameters
| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `urls` | `string[]` | *(required)* | HTTP/HTTPS or `.onion` URLs to fetch |
| `method` | `"GET" \| "HEAD" \| "POST"` | `"GET"` | HTTP method |
| `headers` | `object` | `{}` | Optional request headers |
| `rotateCircuitPerRequest` | `boolean` | `false` | Request a new Tor circuit before subsequent URLs |
| `verifyTor` | `boolean` | `true` | Verify Tor exit IP before fetching |
| `timeoutSeconds` | `integer` | `30` | Request timeout (`5`–`120`) |

## Local Development
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
pytest
ruff check .
```

## Deploy to Apify
1. Push this repository to GitHub (public or private).
2. In **Apify Console** → **Actors** → **Create new** → **Link GitHub repository**.
3. Build and run using the default input (`https://check.torproject.org/api/ip`).

## License
MIT
