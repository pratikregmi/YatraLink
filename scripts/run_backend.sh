#!/usr/bin/env bash

set -euo pipefail

PORT="${PORT:-8001}"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"

cd "$BACKEND_DIR"

listener_pids="$(lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true)"

if [[ -n "$listener_pids" ]]; then
  for pid in $listener_pids; do
    command_line="$(ps -p "$pid" -o command= 2>/dev/null || true)"

    if [[ "$command_line" == *"uvicorn"* && "$command_line" == *"app.main:app"* && "$command_line" == *"--port $PORT"* ]]; then
      echo "Stopping existing YatraLink backend process $pid on port $PORT"
      kill "$pid" 2>/dev/null || true
    else
      echo "Port $PORT is already used by an unrelated process:"
      echo "  PID $pid: $command_line"
      echo "Stop that process manually or choose another port with PORT=..."
      exit 1
    fi
  done

  for attempt in {1..20}; do
    if ! lsof -tiTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      break
    fi
    sleep 0.1
  done
fi

if lsof -tiTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "YatraLink backend did not release port $PORT. Check it with:"
  echo "  lsof -nP -iTCP:$PORT -sTCP:LISTEN"
  exit 1
fi

echo "Starting YatraLink backend on port $PORT"
exec python3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port "$PORT"
