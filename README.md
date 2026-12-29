# Tor Network HTTP Fetcher (Apify Actor)

[![Test & Verify Tor Actor](https://github.com/krawlo/tor-apify-actor/actions/workflows/test-tor.yml/badge.svg)](https://github.com/krawlo/tor-apify-actor/actions/workflows/test-tor.yml)

A simple, ready-to-deploy **Apify Actor** that sends web requests through the **Tor network** — including regular websites (`http`/`https`) and **`.onion` sites** — with automatic IP rotation.

---

## How It Works (Simple Version)

```text
Your Input (URLs)
      │
      ▼
Apify Actor (Python + httpx)
      │  SOCKS5 (127.0.0.1:9050)
      ▼
Tor Daemon inside Docker
      │  Encrypted Tor Circuit
      ▼
Target Website / .onion Site
```

> **Why not a normal VPN?**  
> Apify runs Actors inside locked-down Docker containers without kernel network privileges (`NET_ADMIN`), so OS-level VPNs (WireGuard/OpenVPN) can't run there. Running Tor inside the container and routing HTTP requests through it is the clean, supported way to use Tor on Apify.

---

## What It Can Do
- **Route requests over Tor** — hides the container's real IP behind a Tor exit node.
- **Access `.onion` links** — DNS is resolved through the Tor SOCKS5 proxy, not locally.
- **Verify Tor before running** — checks `https://check.torproject.org/api/ip` and saves the result to `TOR_STATUS` in Apify's Key-Value Store.
- **Rotate IP per request** — sends `NEWNYM` over Tor's local ControlPort (`127.0.0.1:9051`) to switch circuits between URLs.
- **Browser-like headers** — pass any custom `User-Agent`, `Referer`, `Accept-Language`, etc. in the input JSON.
- **Safe limits** — validates inputs with Pydantic and caps stored response bodies at 512 KB.

---

## Input Parameters

| Field | Type | Default | What it does |
| --- | --- | --- | --- |
| `urls` | `string[]` | *(required)* | List of `http://`, `https://`, or `.onion` URLs to fetch |
| `method` | `"GET" \| "HEAD" \| "POST"` | `"GET"` | HTTP method |
| `headers` | `object` | `{}` | Optional custom HTTP headers (e.g., `User-Agent`) |
| `rotateCircuitPerRequest` | `boolean` | `false` | Switch to a new Tor IP before each URL after the first |
| `verifyTor` | `boolean` | `true` | Confirm traffic is actually leaving through Tor first |
| `timeoutSeconds` | `integer` | `30` | Timeout per request (`5` to `120` seconds) |

### Example Input
```json
{
  "urls": [
    "https://check.torproject.org/api/ip",
    "http://2gzyxa5ihm7nsggfxnu52rck2vv4rvmdlkiu3zzui5du4xyclen53wid.onion/"
  ],
  "method": "GET",
  "verifyTor": true,
  "rotateCircuitPerRequest": true,
  "timeoutSeconds": 45
}
```

### Example Output (Dataset Record)
```json
{
  "url": "https://check.torproject.org/api/ip",
  "method": "GET",
  "ok": true,
  "status_code": 200,
  "tor_ip": "185.220.101.16",
  "elapsed_ms": 1326.44,
  "headers": {},
  "body": "{\"IsTor\":true,\"IP\":\"185.220.101.16\"}",
  "body_truncated": false,
  "error": null
}
```

---

## How to Run on Apify (No Coding Needed)
1. Go to **Apify Console** → **Actors** → **Create new**.
2. Choose **Link GitHub repository** and pick `krawlo/tor-apify-actor`.
3. Click **Build**.
4. Enter your target URLs in the **Input** tab and click **Start**.
5. Check:
   - **Key-Value Store → `TOR_STATUS`** for your verified Tor exit IP.
   - **Dataset** for each fetched page's status, headers, body, and timing.

---

## Local Development & Docker

### Run tests locally
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

pip install -e ".[dev]"
pytest -v
ruff check .
```

### Build & run with Docker
```bash
docker build -t tor-apify-actor .
docker run --rm tor-apify-actor
```

---

## Verified Live CI Checks
Every push to `main` runs [`.github/workflows/test-tor.yml`](.github/workflows/test-tor.yml):
- Lints with `ruff` and runs unit tests with `pytest`
- Builds the `Dockerfile` with `tor`
- Boots Tor inside the container, verifies `is_tor: true`
- Rotates the Tor circuit via `ControlPort` (`NEWNYM`)
- Fetches both clearnet (`check.torproject.org`) and `.onion` targets

## License
[MIT](LICENSE)
