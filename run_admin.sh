#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "Error: python3 (or python) is not installed or not on PATH." >&2
  exit 1
fi

VENV_DIR="$SCRIPT_DIR/.venv"
VENV_PYTHON="$VENV_DIR/bin/python"

if [ ! -x "$VENV_PYTHON" ]; then
  echo "Creating virtual environment in .venv..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
  echo "Installing dependencies from requirements.txt..."
  "$VENV_PYTHON" -m pip install --upgrade pip >/dev/null
  "$VENV_PYTHON" -m pip install -r "$SCRIPT_DIR/requirements.txt"
else
  if ! "$VENV_PYTHON" -c "import fastapi, uvicorn, requests, PIL" >/dev/null 2>&1; then
    echo "Installing missing dependencies..."
    "$VENV_PYTHON" -m pip install -r "$SCRIPT_DIR/requirements.txt"
  fi
fi

GAMES_JSON="$SCRIPT_DIR/data/games.json"
CSV_FILE="$SCRIPT_DIR/bgg_import.csv"
if [ ! -f "$GAMES_JSON" ] && [ -f "$CSV_FILE" ]; then
  echo "Seeding initial database from bgg_import.csv..."
  "$VENV_PYTHON" "$SCRIPT_DIR/import_csv.py"
  "$VENV_PYTHON" "$SCRIPT_DIR/publish.py" --build-only
fi

URL="http://127.0.0.1:8000"
echo "Starting local admin server at $URL (Ctrl+C to stop)..."

(
  for _ in $(seq 1 30); do
    sleep 0.3
    if "$VENV_PYTHON" -c "import urllib.request; urllib.request.urlopen('$URL', timeout=1)" >/dev/null 2>&1; then
      if command -v xdg-open >/dev/null 2>&1 && { [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; }; then
        xdg-open "$URL" >/dev/null 2>&1 || true
      elif command -v open >/dev/null 2>&1; then
        open "$URL" >/dev/null 2>&1 || true
      fi
      break
    fi
  done
) &

exec "$VENV_PYTHON" -m uvicorn app:app --host 127.0.0.1 --port 8000
