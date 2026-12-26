#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -f ".env" ]; then
  cp .env.example .env
fi

PY_EXE=".venv/bin/python"
if [ ! -x "$PY_EXE" ]; then
  echo "[Setup] Creating virtual environment..."
  if command -v uv >/dev/null 2>&1; then
    uv venv .venv
    uv pip install -r app/requirements.txt --python "$PY_EXE"
  else
    python3 -m venv .venv
    "$PY_EXE" -m pip install -r app/requirements.txt
  fi
fi

echo "[Start] Multi-Social Video Studio -> http://127.0.0.1:8765"
if command -v xdg-open >/dev/null 2>&1; then
  (sleep 2 && xdg-open "http://127.0.0.1:8765") &
elif command -v open >/dev/null 2>&1; then
  (sleep 2 && open "http://127.0.0.1:8765") &
fi

"$PY_EXE" -m uvicorn app.main:app --host 127.0.0.1 --port 8765
