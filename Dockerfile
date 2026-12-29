FROM apify/actor-python:3.11

USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends tor \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /var/lib/tor /etc/tor \
    && chown -R root:root /var/lib/tor \
    && chmod 700 /var/lib/tor

COPY torrc /etc/tor/torrc

WORKDIR /usr/src/app

COPY pyproject.toml ./
RUN pip install --no-cache-dir .

COPY src ./src
COPY .actor ./.actor
COPY entrypoint.sh ./entrypoint.sh
RUN chmod +x ./entrypoint.sh

CMD ["./entrypoint.sh"]
