#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PYTHON_BIN=""
for candidate in python3 /opt/miniconda3/bin/python3 /Users/mydoc/.venv/bin/python3 /Library/Frameworks/Python.framework/Versions/3.10/bin/python3; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import yaml" >/dev/null 2>&1; then
    PYTHON_BIN="$candidate"
    break
  fi
done

if [ -z "$PYTHON_BIN" ]; then
  echo "Error: No Python 3 environment with PyYAML found." >&2
  exit 1
fi

"$PYTHON_BIN" "$SCRIPT_DIR/sync_and_deploy.py" "$@"
