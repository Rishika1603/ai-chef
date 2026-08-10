#!/usr/bin/env bash
# start.sh — idempotent starter for the AI Chef stack (no root needed).
#   start.sh          ensure backend + tunnel are running
#   start.sh backend  ensure only the FastAPI server
#   start.sh tunnel   ensure only the Cloudflare tunnel
# Safe to run from cron every minute (no-op when everything is up).
set -u

APP_DIR="$HOME/Projects/ai-chef"
LOG_DIR="$HOME/.ai-chef"
URL_FILE="$LOG_DIR/tunnel-url.txt"
CLOUDFLARED="$HOME/.local/bin/cloudflared"
mkdir -p "$LOG_DIR"

ensure_backend() {
  if ! ss -tln 2>/dev/null | grep -q ':8000 '; then
    echo "[$(date '+%F %T')] uvicorn down -> starting" >> "$LOG_DIR/server.log"
    cd "$APP_DIR" && nohup .venv/bin/uvicorn backend.api.app:app --host 0.0.0.0 --port 8000 \
      >> "$LOG_DIR/server.log" 2>&1 &
    sleep 1.5
  fi
}

ensure_tunnel() {
  if ! pgrep -f 'cloudflared tunnel --url http://localhost:8000' >/dev/null 2>&1; then
    echo "[$(date '+%F %T')] tunnel down -> starting" >> "$LOG_DIR/server.log"
    nohup "$CLOUDFLARED" tunnel --url http://localhost:8000 --no-autoupdate \
      >> "$LOG_DIR/tunnel.log" 2>&1 &
  fi
  # keep the tunnel-url file fresh with the LATEST url from the log
  local url
  url=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG_DIR/tunnel.log" 2>/dev/null | tail -1)
  [ -n "$url" ] && echo "$url" > "$URL_FILE"
}

case "${1:-all}" in
  backend) ensure_backend ;;
  tunnel) ensure_tunnel ;;
  *) ensure_backend; ensure_tunnel ;;
esac
