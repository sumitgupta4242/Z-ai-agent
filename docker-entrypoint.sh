#!/bin/bash
set -e

# Link credentials from volume mount into working dir
# This lets token.json and client_secret.json persist across container restarts
if [ -f "/app/credentials/client_secret.json" ]; then
    cp /app/credentials/client_secret.json /app/client_secret.json
    echo "[entrypoint] client_secret.json loaded from volume."
fi

if [ -f "/app/credentials/token.json" ]; then
    cp /app/credentials/token.json /app/token.json
    echo "[entrypoint] token.json loaded from volume."
fi

# Write back any newly created token.json to the volume after auth
# (The app writes token.json to /app — we mirror it back on exit via trap)
_sync_credentials() {
    if [ -f "/app/token.json" ]; then
        cp /app/token.json /app/credentials/token.json
        echo "[entrypoint] token.json synced back to volume."
    fi
}
trap _sync_credentials EXIT

echo "[entrypoint] Starting Streamlit on port 8501..."
exec streamlit run ui/app.py \
    --server.port=8501 \
    --server.address=0.0.0.0 \
    --server.headless=true \
    --browser.gatherUsageStats=false