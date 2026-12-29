"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be an integer, got {raw!r}") from exc


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Environment variable {name} must be a number, got {raw!r}") from exc


@dataclass(frozen=True, slots=True)
class TorConfig:
    """Immutable configuration for the local Tor proxy and controller."""

    socks_host: str = "127.0.0.1"
    socks_port: int = 9050
    control_host: str = "127.0.0.1"
    control_port: int = 9051
    control_password: str | None = None
    check_url: str = "https://check.torproject.org/api/ip"
    bootstrap_timeout_seconds: int = 90
    rotation_wait_seconds: float = 3.0
    max_response_body_bytes: int = 512_000

    @property
    def socks_proxy_url(self) -> str:
        """SOCKS5 proxy URL; httpx/httpcore resolves DNS through the proxy."""
        return f"socks5://{self.socks_host}:{self.socks_port}"

    @classmethod
    def from_env(cls) -> TorConfig:
        """Build configuration from environment variables with safe defaults."""
        return cls(
            socks_host=os.getenv("TOR_SOCKS_HOST", "127.0.0.1").strip(),
            socks_port=_get_int("TOR_SOCKS_PORT", 9050),
            control_host=os.getenv("TOR_CONTROL_HOST", "127.0.0.1").strip(),
            control_port=_get_int("TOR_CONTROL_PORT", 9051),
            control_password=os.getenv("TOR_CONTROL_PASSWORD") or None,
            check_url=os.getenv("TOR_CHECK_URL", "https://check.torproject.org/api/ip").strip(),
            bootstrap_timeout_seconds=_get_int("TOR_BOOTSTRAP_TIMEOUT_SECONDS", 90),
            rotation_wait_seconds=_get_float("TOR_ROTATION_WAIT_SECONDS", 3.0),
            max_response_body_bytes=_get_int("MAX_RESPONSE_BODY_BYTES", 512_000),
        )
