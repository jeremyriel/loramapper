#!/usr/bin/env bash
# LoRaMapper one-click launcher (macOS / Linux).
#  1. creates a virtual environment in .venv if needed (Python 3.12+)
#  2. verifies every pinned package in requirements.txt; installs anything missing
#  3. starts the server and opens the browser
# Port: 47615 by default; override with  LORAMAPPER_PORT=xxxxx ./start.sh
set -euo pipefail
cd "$(dirname "$0")"

VENV=".venv"
PY="$VENV/bin/python"
say() { printf '[LoRaMapper] %s\n' "$*"; }

py_ok() { "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; }

if [ ! -x "$PY" ] || ! py_ok "$PY"; then
  say "Creating virtual environment in $VENV ..."
  rm -rf "$VENV"
  if command -v uv >/dev/null 2>&1; then
    uv venv --python 3.12 "$VENV"
  else
    BASE=""
    for c in python3.14 python3.13 python3.12 python3 python; do
      if command -v "$c" >/dev/null 2>&1 && py_ok "$(command -v "$c")"; then BASE="$(command -v "$c")"; break; fi
    done
    if [ -z "$BASE" ]; then
      say "Python 3.12 or newer is required. Install it from https://www.python.org/downloads/ (or install uv) and run again."
      exit 1
    fi
    "$BASE" -m venv "$VENV"
  fi
fi

if ! "$PY" -m loramapper.checkdeps; then
  say "Installing dependencies from requirements.txt ..."
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python "$PY" -r requirements.txt
  else
    "$PY" -m pip --version >/dev/null 2>&1 || "$PY" -m ensurepip --upgrade
    "$PY" -m pip install --disable-pip-version-check -r requirements.txt
  fi
  if ! "$PY" -m loramapper.checkdeps; then
    say "Dependencies are still missing after install - see messages above."
    exit 1
  fi
fi

exec "$PY" -m loramapper --open "$@"
