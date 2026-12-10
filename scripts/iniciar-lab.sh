#!/usr/bin/env sh
set -eu
lab_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
exec "$lab_root/.venv/bin/python" "$lab_root/scripts/iniciar_laboratorio.py" "$@"
