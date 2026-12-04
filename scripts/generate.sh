#!/usr/bin/env bash
# Generate the ontology reference pages from the pinned abi .ttl files.
#
#   1. installs the generator's pinned Python dependencies into .cache/pydeps
#      (pip --target: no virtualenv, never touches the system Python);
#   2. fetches the abi revision pinned in abi.lock into .cache/abi/<sha>;
#   3. runs generator/generate.py, which rewrites site/docs/{abi,bfo,cco,applications}
#      and site/src/data/ontology (both git-ignored build output).
#
# Needs Python >= 3.9 with pip, and git. Set PYTHON to pick an interpreter.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEPS="$ROOT/.cache/pydeps"
REQUIREMENTS="$ROOT/generator/requirements.txt"

find_python() {
  local candidate
  for candidate in ${PYTHON:-} python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 &&
      "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
      echo "$candidate"
      return 0
    fi
  done
  echo "generate: Python >= 3.9 is required (set PYTHON=/path/to/python3)" >&2
  return 1
}

PY="$(find_python)"
echo "generate: using $("$PY" --version 2>&1) ($(command -v "$PY"))" >&2

# Reinstall the dependencies only when requirements.txt or the interpreter changes.
STAMP="$DEPS/.stamp"
WANT="$("$PY" -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest(), sys.version.split()[0])' "$REQUIREMENTS")"
if [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$WANT" ]; then
  rm -rf "$DEPS"
  "$PY" -m pip install --quiet --disable-pip-version-check --no-warn-script-location \
    --target "$DEPS" -r "$REQUIREMENTS"
  echo "$WANT" >"$STAMP"
fi

export PYTHONPATH="$DEPS"
export PYTHONDONTWRITEBYTECODE=1
ABI_DIR="$("$PY" "$ROOT/generator/fetch_abi.py")"
"$PY" "$ROOT/generator/generate.py" --abi "$ABI_DIR" "$@"
