#!/usr/bin/env bash
set -euo pipefail
script_directory="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -x "$script_directory/.venv/bin/python" ]]; then
    echo "Project virtual environment missing. Run from the project directory:" >&2
    echo "  python3 -m venv .venv --system-site-packages" >&2
    echo "  .venv/bin/python -m pip install -r requirements.txt" >&2
    exit 1
fi
exec "$script_directory/.venv/bin/python" "$script_directory/run_all.py" "$@"
