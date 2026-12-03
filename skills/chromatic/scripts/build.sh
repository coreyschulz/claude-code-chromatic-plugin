#!/usr/bin/env bash
# Build a GB Studio project into a ROM with the headless GB Studio CLI.
#
#   build.sh <project folder | project.gbsproj> [output.gbc]
#
# Default output: <project>/build/rom/<folder name>.gbc
# Next to the ROM it also writes <name>.sym and <name>.globals, which
# playtest.py uses to read game variables, the player position and the scene.
set -euo pipefail

ROOT="${CHROMATIC_HOME:-$HOME/.chromatic-dev}"
CLI="$ROOT/gb-studio/out/cli/gb-studio-cli.js"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

[[ $# -ge 1 ]] || { echo "Usage: build.sh <project folder | project.gbsproj> [output.gbc]" >&2; exit 1; }
[[ -f "$CLI" ]] || { echo "GB Studio CLI missing; run: $HERE/setup.sh apply" >&2; exit 1; }

project="$1"
[[ -d "$project" ]] && project="$project/project.gbsproj"
[[ -f "$project" ]] || { echo "No project file at $project" >&2; exit 1; }
project="$(cd "$(dirname "$project")" && pwd)/$(basename "$project")"
project_dir="$(dirname "$project")"

out="${2:-$project_dir/build/rom/$(basename "$project_dir").gbc}"
mkdir -p "$(dirname "$out")"
out="$(cd "$(dirname "$out")" && pwd)/$(basename "$out")"

# GB Studio compiles in $TMPDIR/_gbsbuild; give each project its own so two
# builds never share a work folder.
work="$ROOT/tmp/$(printf '%s' "$project_dir" | shasum | cut -c1-12)"
mkdir -p "$work"

log="$work/build.log"
if ! TMPDIR="$work" NODE_NO_WARNINGS=1 node "$CLI" make:rom "$project" "$out" >"$log" 2>&1; then
  echo "BUILD FAILED (full log: $log)" >&2
  grep -v '^\s*$' "$log" | tail -40 >&2
  exit 1
fi
[[ -s "$out" ]] || { echo "BUILD FAILED: no ROM produced (log: $log)" >&2; tail -40 "$log" >&2; exit 1; }
grep -i -E 'warning|exceeds|too many' "$log" | sort -u | head -20 || true

rom_build="$work/_gbsbuild/build/rom"
sym="$(ls "$rom_build"/*.sym 2>/dev/null | head -1 || true)"
[[ -n "$sym" ]] && cp "$sym" "${out%.*}.sym"
[[ -f "$rom_build/globals.i" ]] && cp "$rom_build/globals.i" "${out%.*}.globals"

node "$HERE/chromatic.mjs" info "$out"
