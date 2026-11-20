#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi
task_workflow_dir="$PWD"
task_renderer_dir="$PWD/../notebook-renderer-poc"
task_bundled_python="/Users/morshu/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
if [ -n "${NOTEBOOK_PYTHON:-}" ]; then
  task_python="$NOTEBOOK_PYTHON"
elif [ -x "$task_bundled_python" ]; then
  task_python="$task_bundled_python"
else
  task_python="$(command -v python3)"
fi

export PYTHONPATH="$task_renderer_dir/.deps:$task_renderer_dir:$task_workflow_dir${PYTHONPATH:+:$PYTHONPATH}"
if [ "${1:-}" = "--setup" ]; then
  shift
  "$task_python" -m pip install --cache-dir "$task_renderer_dir/.runtime/pip-cache" --target "$task_renderer_dir/.deps" -r "$task_renderer_dir/requirements.lock.txt"
  "$task_python" "$task_renderer_dir/scripts/setup_runtime.py"
  export NOTEBOOK_TECTONIC="${NOTEBOOK_TECTONIC:-$task_renderer_dir/.runtime/bin/tectonic}"
  task_setup_output="$task_renderer_dir/.runtime/workflow-cache-bootstrap"
  if [ ! -f "$task_setup_output/verification.json" ]; then
    "$task_python" -m notebook_poc build "$task_renderer_dir/fixtures/baseline.json" --edition TEST-EDITION-A --output "$task_setup_output" --warm-cache
  fi
fi
if ! "$task_python" -c 'import jsonschema, pypdf, yaml' >/dev/null 2>&1; then
  echo "Dependencies are missing. Run ./run_workflow.sh --setup once."
  exit 1
fi
if [ -z "${NOTEBOOK_TECTONIC:-}" ] && [ -x "$task_renderer_dir/.runtime/bin/tectonic" ]; then
  export NOTEBOOK_TECTONIC="$task_renderer_dir/.runtime/bin/tectonic"
fi
exec "$task_python" -m notebook_workflow "$@"
