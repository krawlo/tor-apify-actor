"""Validated input and output models for the Actor."""

from __future__ import annotations

from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator

HttpMethod = Literal["GET", "HEAD", "POST"]


class ActorInput(BaseModel):
    """Input schema matching .actor/input_schema.json."""

    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    urls: list[str] = Field(..., min_length=1, description="HTTP/HTTPS or .onion URLs to fetch.")
    method: HttpMethod = Field(default="GET")
    headers: dict[str, str] = Field(default_factory=dict)
    rotate_circuit_per_request: bool = Field(default=False, alias="rotateCircuitPerRequest")
    verify_tor: bool = Field(default=True, alias="verifyTor")
    timeout_seconds: int = Field(default=30, ge=5, le=120, alias="timeoutSeconds")

    @field_validator("urls")
    @classmethod
    def validate_urls(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for raw in value:
            url = raw.strip()
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError(f"Invalid URL (must be http/https with host): {raw!r}")
            cleaned.append(url)
        return cleaned

    @field_validator("headers")
    @classmethod
    def validate_headers(cls, value: dict[str, str]) -> dict[str, str]:
        return {str(k).strip(): str(v) for k, v in value.items() if str(k).strip()}


class TorCheckResult(BaseModel):
    """Result from checking Tor exit connectivity."""

    is_tor: bool
    ip: str | None = None
    error: str | None = None


class FetchResult(BaseModel):
    """Dataset record emitted for each requested URL."""

    url: str
    method: HttpMethod
    ok: bool
    status_code: int | None = None
    tor_ip: str | None = None
    elapsed_ms: float
    headers: dict[str, str] = Field(default_factory=dict)
    body: str | None = None
    body_truncated: bool = False
    error: str | None = None
