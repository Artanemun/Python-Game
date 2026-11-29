#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=== Neon Descent ==="

# 1) Check Python
if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  echo "[ERROR] Python 3 is not installed."
  echo "        Install it with your package manager, e.g.:"
  echo "          Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
  echo "          Fedora:        sudo dnf install python3 python3-pip"
  echo "          Arch:          sudo pacman -S python python-pip"
  exit 1
fi

# 2) Install dependencies if Flask is missing
if ! "$PY" -c "import flask" >/dev/null 2>&1; then
  echo "[..] Flask not found. Installing dependencies..."
  "$PY" -m pip install -r requirements.txt
fi

# 3) Run
echo "[OK] Starting server at http://127.0.0.1:8000"
echo "     Press Ctrl+C to stop."
"$PY" app.py
