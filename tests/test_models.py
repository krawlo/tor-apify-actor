"""Unit tests for Actor input/output validation models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.models import ActorInput, FetchResult


def test_actor_input_accepts_valid_camel_case_payload() -> None:
    payload = ActorInput.model_validate(
        {
            "urls": ["https://check.torproject.org/api/ip", "http://example.onion/"],
            "method": "GET",
            "headers": {"User-Agent": "tor-apify-actor"},
            "rotateCircuitPerRequest": True,
            "verifyTor": True,
            "timeoutSeconds": 45,
        }
    )
    assert len(payload.urls) == 2
    assert payload.rotate_circuit_per_request is True
    assert payload.timeout_seconds == 45


def test_actor_input_rejects_empty_urls() -> None:
    with pytest.raises(ValidationError):
        ActorInput.model_validate({"urls": []})


def test_actor_input_rejects_invalid_scheme() -> None:
    with pytest.raises(ValidationError):
        ActorInput.model_validate({"urls": ["ftp://example.com/file"]})


def test_actor_input_rejects_timeout_out_of_bounds() -> None:
    with pytest.raises(ValidationError):
        ActorInput.model_validate({"urls": ["https://example.com"], "timeoutSeconds": 2})


def test_fetch_result_serializes_cleanly() -> None:
    result = FetchResult(
        url="https://check.torproject.org/api/ip",
        method="GET",
        ok=True,
        status_code=200,
        tor_ip="185.220.101.1",
        elapsed_ms=123.45,
        body='{"IsTor":true}',
    )
    dumped = result.model_dump(mode="json")
    assert dumped["ok"] is True
    assert dumped["status_code"] == 200
