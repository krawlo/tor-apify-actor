"""Apify Actor entry point."""

from __future__ import annotations

import asyncio

from apify import Actor
from pydantic import ValidationError

from src.config import TorConfig
from src.models import ActorInput
from src.tor_client import TorClient, TorClientError


async def main() -> None:
    """Validate Actor input, verify Tor connectivity, fetch URLs, and save results."""
    async with Actor:
        raw_input = await Actor.get_input() or {}
        try:
            actor_input = ActorInput.model_validate(raw_input)
        except ValidationError as exc:
            await Actor.fail(status_message=f"Invalid input: {exc}")
            return

        try:
            config = TorConfig.from_env()
        except ValueError as exc:
            await Actor.fail(status_message=f"Invalid configuration: {exc}")
            return

        client = TorClient(config)
        Actor.log.info(
            "Waiting for Tor SOCKS proxy at %s:%s...",
            config.socks_host,
            config.socks_port,
        )
        try:
            await client.wait_for_ready()
        except TorClientError as exc:
            await Actor.fail(status_message=str(exc))
            return

        current_ip: str | None = None
        if actor_input.verify_tor:
            status = await client.check_tor(timeout_seconds=actor_input.timeout_seconds)
            await Actor.set_value("TOR_STATUS", status.model_dump(mode="json"))
            if not status.is_tor:
                detail = status.error or "check.torproject.org reported IsTor=false"
                await Actor.fail(status_message=f"Tor verification failed: {detail}")
                return
            current_ip = status.ip
            Actor.log.info("Verified Tor exit IP: %s", current_ip)

        for idx, url in enumerate(actor_input.urls):
            if idx > 0 and actor_input.rotate_circuit_per_request:
                Actor.log.info("Rotating Tor circuit before request %d...", idx + 1)
                try:
                    await client.rotate_circuit()
                except TorClientError as exc:
                    Actor.log.warning("Circuit rotation failed: %s", exc)
                else:
                    if actor_input.verify_tor:
                        status = await client.check_tor(timeout_seconds=actor_input.timeout_seconds)
                        if status.is_tor:
                            current_ip = status.ip
                            Actor.log.info("New Tor exit IP: %s", current_ip)

            Actor.log.info("Fetching %s %s via Tor", actor_input.method, url)
            result = await client.fetch(
                url=url,
                method=actor_input.method,
                headers=actor_input.headers,
                timeout_seconds=actor_input.timeout_seconds,
                tor_ip=current_ip,
            )
            await Actor.push_data(result.model_dump(mode="json"))

        Actor.log.info("Completed %d request(s).", len(actor_input.urls))


if __name__ == "__main__":
    asyncio.run(main())
