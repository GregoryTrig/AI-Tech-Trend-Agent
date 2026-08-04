#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if command -v python3 >/dev/null 2>&1; then
	exec python3 main.py
elif command -v python >/dev/null 2>&1; then
	exec python main.py
else
	echo "Error: Python is not installed or not available in PATH." >&2
	exit 1
fi
