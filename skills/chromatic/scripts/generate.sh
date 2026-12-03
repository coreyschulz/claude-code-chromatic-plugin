#!/usr/bin/env bash
# Run a project's make_game.py with the authoring library (gbs.py) importable.
#
#   generate.sh [project folder]        default: the current folder
#
# The generator rewrites the GB Studio project files in that folder. Follow it
# with build.sh to get a ROM.
set -euo pipefail

ROOT="${CHROMATIC_HOME:-$HOME/.chromatic-dev}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

project="${1:-.}"
[[ -d "$project" ]] || { echo "No such folder: $project" >&2; exit 1; }
project="$(cd "$project" && pwd)"
[[ -f "$project/make_game.py" ]] || { echo "No make_game.py in $project" >&2; exit 1; }
[[ -x "$ROOT/venv/bin/python" ]] || { echo "Python environment missing; run: $HERE/setup.sh apply" >&2; exit 1; }

cd "$project"
PYTHONPATH="$HERE${PYTHONPATH:+:$PYTHONPATH}" exec "$ROOT/venv/bin/python" make_game.py
