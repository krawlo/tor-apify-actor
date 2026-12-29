"""Create and build the tor-apify-actor on Apify using apify-client."""

from __future__ import annotations

import os
import sys

from apify_client import ApifyClient

ACTOR_NAME = "tor-apify-actor"
GITHUB_REPO_URL = "https://github.com/krawlo/tor-apify-actor"


def main() -> None:
    token = os.getenv("APIFY_TOKEN", "").strip()
    if not token:
        print(
            "Error: APIFY_TOKEN environment variable is not set.\n"
            "Get it from Apify Console -> Settings -> Integrations, then run:\n"
            '  $env:APIFY_TOKEN="your_token_here"; python scripts/deploy_apify.py',
            file=sys.stderr,
        )
        sys.exit(1)

    client = ApifyClient(token)
    user = client.user().get()
    username = user.username if user else "unknown"
    print(f"Authenticated to Apify as: {username}")

    actor = client.actors().create(
        name=ACTOR_NAME,
        title="Tor Network HTTP Fetcher",
        description=(
            "Routes HTTP/HTTPS and .onion requests through the Tor network "
            "via SOCKS5 with circuit verification and optional IP rotation."
        ),
        is_public=False,
        versions=[
            {
                "versionNumber": "0.1",
                "sourceType": "GIT_REPO",
                "gitRepoUrl": f"{GITHUB_REPO_URL}#main",
                "buildTag": "latest",
            }
        ],
    )
    actor_id = actor.id
    print(f"Created Actor: {actor_id} (https://console.apify.com/actors/{actor_id})")

    build = client.actor(actor_id).build(version_number="0.1", tag="latest", wait_for_finish=300)
    print(f"Build status: {build.status} (id: {build.id})")


if __name__ == "__main__":
    main()
