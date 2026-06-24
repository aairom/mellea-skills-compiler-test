#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# start.sh — launch the Mellea Skills Compiler Demo in detached mode
# Usage: ./scripts/start.sh [port]
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

PORT="${1:-8080}"
LOG_FILE="$PROJECT_ROOT/app.log"
PID_FILE="$PROJECT_ROOT/.app.pid"
ENV_FILE="$PROJECT_ROOT/.env"

# ── Load .env if present ──────────────────────────────────────────────────────
if [[ -f "$ENV_FILE" ]]; then
  echo "📋 Loading environment from .env..."
  # Export every non-comment, non-empty line
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
else
  echo "ℹ️  No .env file found. Copy .env.example to .env and fill in your credentials."
  echo "   Example: cp .env.example .env"
fi

# ── Check for existing instance ───────────────────────────────────────────────
if [[ -f "$PID_FILE" ]]; then
  OLD_PID=$(cat "$PID_FILE")
  if kill -0 "$OLD_PID" 2>/dev/null; then
    echo "⚠️  App is already running (PID $OLD_PID). Stop it first: ./scripts/stop.sh"
    exit 1
  else
    rm -f "$PID_FILE"
  fi
fi

# ── Virtual environment ───────────────────────────────────────────────────────
VENV_DIR="$PROJECT_ROOT/venv"
if [[ ! -d "$VENV_DIR" ]]; then
  echo "🔧 Creating virtual environment..."
  python3 -m venv "$VENV_DIR"
fi

echo "📦 Installing / updating dependencies..."
"$VENV_DIR/bin/pip" install --quiet -r requirements.txt

# ── Launch ────────────────────────────────────────────────────────────────────
echo "🚀 Starting Mellea Skills Compiler Demo..."
nohup "$VENV_DIR/bin/uvicorn" app:app \
  --host 0.0.0.0 \
  --port "$PORT" \
  --log-level info \
  > "$LOG_FILE" 2>&1 &

APP_PID=$!
echo "$APP_PID" > "$PID_FILE"

# Give the server a moment to start
sleep 2

if kill -0 "$APP_PID" 2>/dev/null; then
  echo ""
  echo "✅ App is running!"
  echo "   PID : $APP_PID"
  echo "   URL : http://localhost:$PORT"
  echo "   Logs: $LOG_FILE"
  echo ""
  echo "   To stop: ./scripts/stop.sh"
else
  echo "❌ App failed to start. Check logs: $LOG_FILE"
  rm -f "$PID_FILE"
  exit 1
fi
