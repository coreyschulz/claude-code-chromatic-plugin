#!/usr/bin/env bash
# Toolchain setup for the Chromatic game-dev skill.
#
#   setup.sh doctor            report what is installed (changes nothing)
#   setup.sh apply [parts...]  install missing parts (default: all)
#
# Parts: gbdk  cli  emulator  device  (and, only when named: updater)
#   gbdk      GBDK-2020 4.5.0 (lcc compiler) from the official GitHub release
#   cli       GB Studio 4.3.2 headless CLI, built from the official source tag
#   emulator  Python venv with PyBoy 2.7.0 + Pillow, for scripted playtests
#   device    ModRetro's @modretro/chromatic-cli 1.2.1 from npm (flash / detect)
#   updater   Optional second write route for handhelds where chromatic-cli's
#             write fails: a standalone Python 3.10 plus an unpacked copy of the
#             Python library inside the installed Chromatic Firmware Updater app
#             (macOS arm64 only; the app itself must already be installed)
#
# Everything lands in $CHROMATIC_HOME (default ~/.chromatic-dev). The path must
# not contain spaces: GBDK's make-based build breaks on them.
set -euo pipefail

ROOT="${CHROMATIC_HOME:-$HOME/.chromatic-dev}"
GBS_VERSION=4.3.2
GBS_COMMIT=ccb891b2670134ba8237416772eea4ed09d34e1e
GBVM_COMMIT=bd6f41cc5e05cbe6601dcc7f8e2db89bed527fe3
GBDK_VERSION=4.5.0
PYBOY_VERSION=2.7.0
CHROMATIC_CLI_VERSION=1.2.1

case "$(uname -s)-$(uname -m)" in
  Darwin-arm64)  PLATFORM=darwin-arm64; GBDK_ASSET=gbdk-macos-arm64.tar.gz
                 GBDK_SHA=289ee60e46c5a2785a21e35533f84a5131ed4a063b21b0dbdedc9a10af15bf78 ;;
  Darwin-x86_64) PLATFORM=darwin-x64;   GBDK_ASSET=gbdk-macos.tar.gz
                 GBDK_SHA=1aa549d12032d8f6509d11923bb28b1a453098f42597feb378e9a42541f8fd89 ;;
  Linux-x86_64)  PLATFORM=linux-x64;    GBDK_ASSET=gbdk-linux64.tar.gz
                 GBDK_SHA=d7857a5f6d135ee4c249043ca26aad9f2ec8ab5d4106d97720d404114f42605c ;;
  Linux-aarch64) PLATFORM=linux-arm64;  GBDK_ASSET=gbdk-linux-arm64.tar.gz
                 GBDK_SHA=31eb2235f0fdb60163d0b1e9574a022098d6069cd56606a1daca4478a46e0439 ;;
  *) echo "Unsupported platform: $(uname -s)-$(uname -m)" >&2; exit 1 ;;
esac

GBDK_LCC="$ROOT/gbdk/bin/lcc"
VENDOR="$ROOT/gb-studio"
CLI="$VENDOR/out/cli/gb-studio-cli.js"
VENV="$ROOT/venv"
DEVICE_DIR="$ROOT/device"
DEVICE_CLI="$DEVICE_DIR/node_modules/@modretro/chromatic-cli/bin/chromatic-cli.cjs"
UPDATER_APP="${CHROMATIC_UPDATER_APP:-/Applications/ChromaticFirmwareUpdater.app}"
UPDATER_DIR="$ROOT/updater"
PY310="$ROOT/py310/bin/python3.10"
PY310_URL="https://github.com/astral-sh/python-build-standalone/releases/download/20250918/cpython-3.10.18%2B20250918-aarch64-apple-darwin-install_only.tar.gz"
PY310_SHA=5f2a620c5278967c7fe666c9d41dc5d653c1829b3c26f62ece0d818e1a5ff9f8
PYINSTXTRACTOR_VERSION=2026.7.3

say() { printf '%s\n' "$*"; }
need() { command -v "$1" >/dev/null 2>&1 || { echo "Missing required command: $1" >&2; exit 1; }; }

sha256_of() {
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1
  else sha256sum "$1" | cut -d' ' -f1; fi
}

# ---- status probes ---------------------------------------------------------
gbdk_ok()     { [[ -x "$GBDK_LCC" ]]; }
cli_ok()      { [[ -f "$CLI" ]] && [[ "$(node "$CLI" --version 2>/dev/null)" == *"$GBS_VERSION"* ]]; }
emulator_ok() { [[ -x "$VENV/bin/python" ]] && "$VENV/bin/python" -c 'import pyboy, PIL' >/dev/null 2>&1; }
updater_app_version() { /usr/bin/defaults read "$UPDATER_APP/Contents/Info.plist" CFBundleVersion 2>/dev/null; }
updater_ok() {
  [[ -x "$PY310" && -f "$UPDATER_DIR/current" ]] || return 1
  local lib; lib="$(cat "$UPDATER_DIR/current")"
  [[ -d "$lib/libpyretro/cartclinic" && "$lib" == *"/app-$(updater_app_version)/"* ]]
}
device_ok()   { [[ -f "$DEVICE_CLI" ]] && [[ "$(node "$DEVICE_CLI" --version 2>/dev/null)" == "chromatic-cli $CHROMATIC_CLI_VERSION" ]]; }

doctor() {
  local rc=0
  say "root      $ROOT"
  say "node      $(node --version 2>/dev/null || echo MISSING)  (need >= 22)"
  if gbdk_ok;     then say "gbdk      ready    $GBDK_LCC";   else say "gbdk      MISSING"; rc=1; fi
  if cli_ok;      then say "cli       ready    $CLI";        else say "cli       MISSING"; rc=1; fi
  if emulator_ok; then say "emulator  ready    $VENV/bin/python"; else say "emulator  MISSING"; rc=1; fi
  if device_ok;   then say "device    ready    $DEVICE_CLI"; else say "device    MISSING"; rc=1; fi
  if updater_ok;  then say "updater   ready    app $(updater_app_version) (optional second write route)"
  else say "updater   not set up (optional; only needed if 'flash' fails in its drawing phase)"; fi
  return $rc
}

# ---- installers ------------------------------------------------------------
install_gbdk() {
  gbdk_ok && { say "gbdk: already installed"; return; }
  need curl; need tar
  mkdir -p "$ROOT/downloads"
  local archive="$ROOT/downloads/$GBDK_ASSET"
  if [[ ! -f "$archive" ]] || [[ "$(sha256_of "$archive")" != "$GBDK_SHA" ]]; then
    say "gbdk: downloading $GBDK_ASSET"
    curl --fail --silent --show-error --location --proto '=https' --retry 3 \
      --output "$archive.part" \
      "https://github.com/gbdk-2020/gbdk-2020/releases/download/$GBDK_VERSION/$GBDK_ASSET"
    [[ "$(sha256_of "$archive.part")" == "$GBDK_SHA" ]] || {
      rm -f "$archive.part"; echo "gbdk: SHA-256 mismatch, nothing installed" >&2; exit 1; }
    mv "$archive.part" "$archive"
  fi
  tar -xzf "$archive" -C "$ROOT"
  gbdk_ok || { echo "gbdk: archive did not contain bin/lcc" >&2; exit 1; }
  say "gbdk: installed $("$GBDK_LCC" -v 2>&1 | head -1)"
}

install_cli() {
  cli_ok && { say "cli: already built"; return; }
  need git; need node; need corepack
  gbdk_ok || install_gbdk
  local node_major; node_major="$(node -p 'process.versions.node.split(".")[0]')"
  (( node_major >= 22 )) || { echo "cli: Node >= 22 required (found $(node --version))" >&2; exit 1; }

  if [[ ! -d "$VENDOR/.git" ]]; then
    say "cli: cloning gb-studio v$GBS_VERSION"
    git clone --quiet --depth 1 --branch "v$GBS_VERSION" https://github.com/chrismaltby/gb-studio.git "$VENDOR"
  fi
  (
    cd "$VENDOR"
    [[ "$(git rev-parse HEAD)" == "$GBS_COMMIT" ]] || { echo "cli: unexpected gb-studio commit $(git rev-parse HEAD)" >&2; exit 1; }
    git submodule update --quiet --init --depth 1 appData/engine/gbvm
    [[ "$(git -C appData/engine/gbvm rev-parse HEAD)" == "$GBVM_COMMIT" ]] || { echo "cli: unexpected gbvm commit" >&2; exit 1; }

    # GB Studio compiles with the GBDK copy inside its own buildTools tree.
    mkdir -p "buildTools/$PLATFORM"
    if [[ ! -x "buildTools/$PLATFORM/gbdk/bin/lcc" ]]; then
      rm -rf "buildTools/$PLATFORM/gbdk"
      cp -R "$ROOT/gbdk" "buildTools/$PLATFORM/gbdk"
    fi

    say "cli: installing dependencies (a few minutes)"
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0 ELECTRON_SKIP_BINARY_DOWNLOAD=1 \
      corepack yarn install --immutable >"$ROOT/yarn-install.log" 2>&1 \
      || { tail -40 "$ROOT/yarn-install.log" >&2; exit 1; }
    # The CLI runs under plain Node; Electron's package only needs this marker.
    [[ -f node_modules/electron/path.txt ]] || printf 'electron' > node_modules/electron/path.txt

    say "cli: bundling"
    NO_TYPE_CHECKING=1 node node_modules/webpack/bin/webpack.js \
      --config ./src/apps/gb-studio-cli/webpack.cli.config.js >"$ROOT/webpack-cli.log" 2>&1 \
      || { tail -40 "$ROOT/webpack-cli.log" >&2; exit 1; }
  )
  cli_ok || { echo "cli: build finished but $CLI does not report $GBS_VERSION" >&2; exit 1; }
  say "cli: built $CLI"
}

install_emulator() {
  emulator_ok && { say "emulator: already installed"; return; }
  local py=""
  for candidate in python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$candidate" >/dev/null 2>&1 &&
       "$candidate" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then
      py="$candidate"; break
    fi
  done
  [[ -n "$py" ]] || { echo "emulator: need Python 3.10-3.13 (try: brew install python@3.13)" >&2; exit 1; }
  say "emulator: creating venv with $py"
  "$py" -m venv "$VENV"
  "$VENV/bin/python" -m pip install --quiet --upgrade pip
  "$VENV/bin/python" -m pip install --quiet "pyboy==$PYBOY_VERSION" "pillow>=11,<13"
  emulator_ok || { echo "emulator: PyBoy import failed" >&2; exit 1; }
  say "emulator: installed PyBoy $PYBOY_VERSION"
}

install_device() {
  device_ok && { say "device: already installed"; return; }
  need npm
  mkdir -p "$DEVICE_DIR"
  [[ -f "$DEVICE_DIR/package.json" ]] || printf '{"name":"chromatic-device-tools","private":true}\n' > "$DEVICE_DIR/package.json"
  say "device: installing @modretro/chromatic-cli@$CHROMATIC_CLI_VERSION"
  npm install --prefix "$DEVICE_DIR" --save-exact --no-fund --no-audit --loglevel=error \
    "@modretro/chromatic-cli@$CHROMATIC_CLI_VERSION"
  device_ok || { echo "device: chromatic-cli did not report $CHROMATIC_CLI_VERSION" >&2; exit 1; }
  say "device: installed $(node "$DEVICE_CLI" --version)"
}

install_updater() {
  updater_ok && { say "updater: already set up"; return; }
  [[ "$PLATFORM" == darwin-arm64 ]] || { echo "updater: only macOS on Apple Silicon is supported" >&2; exit 1; }
  [[ -x "$UPDATER_APP/Contents/MacOS/ChromaticFirmwareUpdater" ]] || {
    echo "updater: $UPDATER_APP is not installed. Get the Chromatic Firmware Updater from ModRetro first." >&2; exit 1; }
  need curl; need tar
  if [[ ! -x "$PY310" ]]; then
    say "updater: downloading standalone Python 3.10 (the app's library is built for 3.10)"
    mkdir -p "$ROOT/downloads" "$ROOT/py310"
    curl -fsSL --retry 3 -o "$ROOT/downloads/py310.tar.gz" "$PY310_URL"
    [[ "$(sha256_of "$ROOT/downloads/py310.tar.gz")" == "$PY310_SHA" ]] || { echo "updater: Python download failed its checksum" >&2; exit 1; }
    tar -xzf "$ROOT/downloads/py310.tar.gz" -C "$ROOT/py310" --strip-components 1
  fi
  local version target; version="$(updater_app_version)"; target="$UPDATER_DIR/app-$version"
  say "updater: unpacking the Python library from $UPDATER_APP ($version)"
  [[ -x "$UPDATER_DIR/tools/bin/pyinstxtractor-ng" ]] || {
    "$PY310" -m venv "$UPDATER_DIR/tools"
    "$UPDATER_DIR/tools/bin/pip" -q install --disable-pip-version-check "pyinstxtractor-ng==$PYINSTXTRACTOR_VERSION"; }
  rm -rf "$target"; mkdir -p "$target"
  ( cd "$target" && "$UPDATER_DIR/tools/bin/pyinstxtractor-ng" "$UPDATER_APP/Contents/MacOS/ChromaticFirmwareUpdater" >/dev/null )
  local lib="$target/ChromaticFirmwareUpdater_extracted/PYZ.pyz_extracted"
  [[ -d "$lib/libpyretro/cartclinic" ]] || { echo "updater: the app's library was not where expected; this app version may be laid out differently" >&2; exit 1; }
  printf '%s\n' "$lib" > "$UPDATER_DIR/current"
  updater_ok || { echo "updater: setup did not verify" >&2; exit 1; }
  say "updater: ready"
}

# ---- entry -----------------------------------------------------------------
[[ "$ROOT" != *" "* ]] || { echo "CHROMATIC_HOME must not contain spaces: $ROOT" >&2; exit 1; }

command="${1:-doctor}"; shift || true
case "$command" in
  doctor) doctor ;;
  apply)
    mkdir -p "$ROOT"
    parts=("$@"); (( ${#parts[@]} )) || parts=(gbdk cli emulator device)
    for part in "${parts[@]}"; do
      case "$part" in
        gbdk) install_gbdk ;; cli) install_cli ;; emulator) install_emulator ;; device) install_device ;;
        updater) install_updater ;;
        *) echo "Unknown part: $part (gbdk cli emulator device updater)" >&2; exit 1 ;;
      esac
    done
    doctor ;;
  *) echo "Usage: setup.sh doctor | apply [gbdk cli emulator device updater]" >&2; exit 1 ;;
esac
