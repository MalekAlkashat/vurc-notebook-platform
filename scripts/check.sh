#!/bin/sh
set -eu

cd "$(dirname "$0")/.."
task_repo_dir="$PWD"
task_python="${NOTEBOOK_PYTHON:-python3}"
task_node="${NOTEBOOK_NODE:-node}"

if ! command -v "$task_python" >/dev/null 2>&1; then
  echo "Python is unavailable. Install Python 3.11+ or set NOTEBOOK_PYTHON to its executable." >&2
  exit 1
fi
if ! command -v "$task_node" >/dev/null 2>&1; then
  echo "Node.js is unavailable. Install Node.js 24 or set NOTEBOOK_NODE to its executable." >&2
  exit 1
fi

export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$task_repo_dir/notebook-renderer-poc/.deps:$task_repo_dir/notebook-renderer-poc:$task_repo_dir/workflow"

"$task_python" - <<'PY'
import sys

if sys.version_info < (3, 11):
    raise SystemExit("Checks require Python 3.11 or newer.")
try:
    import jsonschema
    import pypdf
    import yaml
    import PIL
    import pillow_heif
except ImportError as error:
    raise SystemExit(
        "Dependencies are unavailable for the selected Python. Install "
        "notebook-renderer-poc/requirements.lock.txt in your environment, "
        "or run workflow setup with the same NOTEBOOK_PYTHON. "
        f"Details: {error}"
    ) from error
print(f"Python {sys.version.split()[0]}: required test dependencies available")
PY

echo "Renderer contract and LaTeX unit tests"
"$task_python" -m unittest discover -s "$task_repo_dir/notebook-renderer-poc/tests" -p 'test_*.py' -v

echo "Workflow storage and synthesis unit tests"
"$task_python" -m unittest discover -s "$task_repo_dir/workflow/tests" -p 'test_*.py' -v

echo "Browser JavaScript syntax"
for task_script in "$task_repo_dir"/workflow/static/*.js; do
  [ -f "$task_script" ] || continue
  echo "Checking ${task_script##*/}"
  "$task_node" --input-type=module --check < "$task_script"
done

"$task_node" workflow/tests/test_issue_picker.mjs
"$task_node" workflow/tests/test_drawing.mjs
"$task_node" --input-type=module --check < workflow/static/vendor/signature-pad.js

echo "Pitboard workflow and immutable notebook storage"
(
  cd "$task_repo_dir/pitboard"
  "$task_node" scripts/test.mjs
)

echo "Repository whitespace and tracked changes"
git -C "$task_repo_dir" diff --check
git -C "$task_repo_dir" diff --cached --check

echo "Repository links and local-data boundaries"
"$task_python" "$task_repo_dir/scripts/check_repository.py"

echo "Quick checks passed. PDF compilation, HTTP acceptance and browser checks are separate."
