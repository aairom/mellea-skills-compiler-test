#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# stop.sh — gracefully stop the Mellea Skills Compiler Demo
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PID_FILE="$PROJECT_ROOT/.app.pid"

if [[ ! -f "$PID_FILE" ]]; then
  echo "ℹ️  No PID file found. App may not be running."
  exit 0
fi

PID=$(cat "$PID_FILE")
if kill -0 "$PID" 2>/dev/null; then
  echo "🛑 Stopping app (PID $PID)..."
  kill -TERM "$PID"
  # Wait up to 5 seconds for clean exit
  for i in $(seq 1 5); do
    if ! kill -0 "$PID" 2>/dev/null; then
      break
    fi
    sleep 1
  done
  if kill -0 "$PID" 2>/dev/null; then
    echo "⚠️  Process did not stop gracefully, force-killing..."
    kill -KILL "$PID"
  fi
  rm -f "$PID_FILE"
  echo "✅ App stopped."
else
  echo "ℹ️  Process $PID is not running (stale PID file removed)."
  rm -f "$PID_FILE"
fi
