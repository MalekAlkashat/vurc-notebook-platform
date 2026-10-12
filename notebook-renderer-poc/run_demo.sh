#!/bin/sh
set -eu
cd "$(dirname "$0")"
task_bundled_python="/Users/morshu/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
if [ -x "$task_bundled_python" ]; then
  task_python="$task_bundled_python"
else
  task_python="$(command -v python3)"
fi
if ! PYTHONPATH="$PWD/.deps" "$task_python" -c 'import jsonschema, pypdf' >/dev/null 2>&1; then
  "$task_python" -m pip install --cache-dir "$PWD/.runtime/pip-cache" --target "$PWD/.deps" -r requirements.lock.txt
fi
if [ -z "${NOTEBOOK_TECTONIC:-}" ]; then
  "$task_python" scripts/setup_runtime.py
  NOTEBOOK_TECTONIC="$PWD/.runtime/bin/tectonic"
  export NOTEBOOK_TECTONIC
fi
export PYTHONPATH="$PWD/.deps:$PWD"
exec "$task_python" scripts/run_acceptance.py "$@"
