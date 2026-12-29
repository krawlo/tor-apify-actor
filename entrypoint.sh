#!/bin/sh
set -eu

TOR_LOG="/tmp/tor.log"
rm -f "$TOR_LOG"

tor -f /etc/tor/torrc --Log "notice file $TOR_LOG" &
TOR_PID=$!

cleanup() {
    kill "$TOR_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Waiting for Tor to bootstrap..."
ATTEMPTS=0
MAX_ATTEMPTS="${TOR_BOOTSTRAP_TIMEOUT_SECONDS:-90}"
while [ "$ATTEMPTS" -lt "$MAX_ATTEMPTS" ]; do
    if [ -f "$TOR_LOG" ] && grep -q "Bootstrapped 100%" "$TOR_LOG"; then
        echo "Tor bootstrap complete."
        break
    fi
    if ! kill -0 "$TOR_PID" 2>/dev/null; then
        echo "Tor exited unexpectedly."
        cat "$TOR_LOG" 2>/dev/null || true
        exit 1
    fi
    ATTEMPTS=$((ATTEMPTS + 1))
    sleep 1
done

if [ "$ATTEMPTS" -ge "$MAX_ATTEMPTS" ]; then
    echo "Timed out waiting for Tor bootstrap."
    cat "$TOR_LOG" 2>/dev/null || true
    exit 1
fi

exec python -m src.main
