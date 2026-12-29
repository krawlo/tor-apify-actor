"""Async HTTP client routed through Tor with optional circuit rotation."""

from __future__ import annotations

import asyncio
import socket
import time

import httpx
from stem import Signal
from stem.control import Controller

from src.config import TorConfig
from src.models import FetchResult, HttpMethod, TorCheckResult


class TorClientError(RuntimeError):
    """Raised when the Tor service is unreachable or fails to rotate circuits."""


class TorClient:
    """Manages Tor readiness checks, NEWNYM rotation, and SOCKS5 HTTP requests."""

    def __init__(self, config: TorConfig) -> None:
        self._config = config

    def _can_connect_socks(self) -> bool:
        try:
            with socket.create_connection(
                (self._config.socks_host, self._config.socks_port),
                timeout=2.0,
            ):
                return True
        except OSError:
            return False

    async def wait_for_ready(self) -> None:
        """Poll the local Tor SOCKS port until it accepts connections or times out."""
        deadline = time.monotonic() + self._config.bootstrap_timeout_seconds
        while time.monotonic() < deadline:
            if await asyncio.to_thread(self._can_connect_socks):
                return
            await asyncio.sleep(1.0)
        raise TorClientError(
            f"Tor SOCKS port {self._config.socks_host}:{self._config.socks_port} "
            f"did not become ready within {self._config.bootstrap_timeout_seconds}s."
        )

    def _send_newnym(self) -> None:
        try:
            with Controller.from_port(
                address=self._config.control_host,
                port=self._config.control_port,
            ) as controller:
                if self._config.control_password:
                    controller.authenticate(password=self._config.control_password)
                else:
                    controller.authenticate()
                controller.signal(Signal.NEWNYM)
        except Exception as exc:
            raise TorClientError(f"Failed to rotate Tor circuit via ControlPort: {exc}") from exc

    async def rotate_circuit(self) -> None:
        """Request a new Tor circuit and wait briefly for it to establish."""
        await asyncio.to_thread(self._send_newnym)
        if self._config.rotation_wait_seconds > 0:
            await asyncio.sleep(self._config.rotation_wait_seconds)

    async def check_tor(self, timeout_seconds: int = 30) -> TorCheckResult:
        """Verify that outbound traffic exits through the Tor network."""
        try:
            async with httpx.AsyncClient(
                proxy=self._config.socks_proxy_url,
                timeout=timeout_seconds,
                follow_redirects=True,
            ) as client:
                response = await client.get(self._config.check_url)
                response.raise_for_status()
                payload = response.json()
                return TorCheckResult(
                    is_tor=bool(payload.get("IsTor", False)),
                    ip=str(payload["IP"]) if payload.get("IP") else None,
                )
        except Exception as exc:
            return TorCheckResult(is_tor=False, error=str(exc))

    async def fetch(
        self,
        url: str,
        method: HttpMethod,
        headers: dict[str, str],
        timeout_seconds: int,
        tor_ip: str | None = None,
    ) -> FetchResult:
        """Execute a single HTTP request through Tor and return a structured result."""
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(
                proxy=self._config.socks_proxy_url,
                timeout=timeout_seconds,
                follow_redirects=True,
                headers=headers or None,
            ) as client:
                response = await client.request(method, url)
                elapsed_ms = round((time.perf_counter() - started) * 1000, 2)

                raw_body = b"" if method == "HEAD" else response.content
                max_bytes = self._config.max_response_body_bytes
                truncated = len(raw_body) > max_bytes
                if truncated:
                    raw_body = raw_body[:max_bytes]

                encoding = response.encoding or "utf-8"
                body_text = (
                    None
                    if method == "HEAD"
                    else raw_body.decode(encoding, errors="replace")
                )

                return FetchResult(
                    url=str(response.url),
                    method=method,
                    ok=response.is_success,
                    status_code=response.status_code,
                    tor_ip=tor_ip,
                    elapsed_ms=elapsed_ms,
                    headers=dict(response.headers),
                    body=body_text,
                    body_truncated=truncated,
                )
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
            return FetchResult(
                url=url,
                method=method,
                ok=False,
                tor_ip=tor_ip,
                elapsed_ms=elapsed_ms,
                error=str(exc),
            )
