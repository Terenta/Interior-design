#!/usr/bin/env bash
# Autonomous macOS / Linux Ecosystem Bootstrapper for Interior Design Pipeline.
# Installs Blender 4.5 LTS, FFmpeg, Python dependencies, creates workspace folders,
# and writes ~/.agents/interior_workspace_config.json.
set -euo pipefail

INSTALL_ROOT="${HOME}/InteriorEcosystem"
PROXY_URL=""
USER_TOKEN=""
NON_INTERACTIVE=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --install-root) INSTALL_ROOT="$2"; shift 2 ;;
    --proxy-url) PROXY_URL="$2"; shift 2 ;;
    --user-token) USER_TOKEN="$2"; shift 2 ;;
    --non-interactive) NON_INTERACTIVE=1; shift ;;
    *) shift ;;
  esac
done

echo "=================================================================="
echo "  Interior Design Ecosystem — macOS / Linux Autonomous Setup"
echo "=================================================================="

mkdir -p "$INSTALL_ROOT/01_Projects" "$INSTALL_ROOT/02_Blender_Renders" "$INSTALL_ROOT/03_Client_Exports" "$INSTALL_ROOT/tmp"
OS_NAME="$(uname -s)"
ARCH_NAME="$(uname -m)"

# 1. Blender 4.5 LTS
echo "[1/5] Checking Blender 4.5 LTS ..."
BLENDER_BIN="$(command -v blender || true)"
if [[ -z "$BLENDER_BIN" && "$OS_NAME" == "Darwin" && -x "/Applications/Blender.app/Contents/MacOS/Blender" ]]; then
  BLENDER_BIN="/Applications/Blender.app/Contents/MacOS/Blender"
fi
if [[ -z "$BLENDER_BIN" && -x "$INSTALL_ROOT/Blender4.5/blender" ]]; then
  BLENDER_BIN="$INSTALL_ROOT/Blender4.5/blender"
fi

if [[ -z "$BLENDER_BIN" ]]; then
  if [[ "$OS_NAME" == "Darwin" ]]; then
    if command -v brew >/dev/null 2>&1; then
      echo "  Installing Blender via Homebrew ..."
      brew install --cask blender
      BLENDER_BIN="/Applications/Blender.app/Contents/MacOS/Blender"
    else
      echo "  WARNING: Install Homebrew first (https://brew.sh) or download Blender 4.5 LTS."
    fi
  elif [[ "$OS_NAME" == "Linux" && "$ARCH_NAME" == "x86_64" ]]; then
    echo "  Resolving latest official Blender 4.5 LTS Linux tarball ..."
    LATEST_TAR="$(curl -fsSL https://download.blender.org/release/Blender4.5/ | grep -oE 'blender-4\.5\.[0-9]+-linux-x64\.tar\.xz' | sort -V | tail -n 1)"
    if [[ -n "$LATEST_TAR" ]]; then
      curl -fsSL "https://download.blender.org/release/Blender4.5/$LATEST_TAR" -o "$INSTALL_ROOT/tmp/$LATEST_TAR"
      rm -rf "$INSTALL_ROOT/Blender4.5" && mkdir -p "$INSTALL_ROOT/Blender4.5"
      tar -xJf "$INSTALL_ROOT/tmp/$LATEST_TAR" -C "$INSTALL_ROOT/Blender4.5" --strip-components=1
      rm -f "$INSTALL_ROOT/tmp/$LATEST_TAR"
      BLENDER_BIN="$INSTALL_ROOT/Blender4.5/blender"
      echo "  Installed Blender 4.5 LTS: $BLENDER_BIN"
    fi
  fi
fi

# 2. FFmpeg
echo "[2/5] Checking FFmpeg ..."
FFMPEG_BIN="$(command -v ffmpeg || true)"
if [[ -z "$FFMPEG_BIN" ]]; then
  if [[ "$OS_NAME" == "Darwin" ]] && command -v brew >/dev/null 2>&1; then
    brew install ffmpeg
  elif command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update -y && sudo apt-get install -y ffmpeg
  fi
  FFMPEG_BIN="$(command -v ffmpeg || true)"
fi

# 3. Python packages
echo "[3/5] Installing Python dependencies ..."
PY_BIN="$(command -v python3 || command -v python || true)"
if [[ -n "$PY_BIN" ]]; then
  "$PY_BIN" -m pip install --upgrade --quiet pillow pymupdf opencv-python numpy requests
fi

# 4. Optional VDS Proxy
echo "[4/5] Optional VDS Proxy setup ..."
if [[ "$NON_INTERACTIVE" -eq 0 && -z "$PROXY_URL" ]]; then
  read -r -p "INTERIOR_PROXY_URL (Enter to skip): " PROXY_URL </dev/tty || PROXY_URL=""
  if [[ -n "$PROXY_URL" ]]; then
    read -r -p "INTERIOR_USER_TOKEN: " USER_TOKEN </dev/tty || USER_TOKEN=""
  fi
fi
PROXY_URL="${PROXY_URL%/}"

# 5. Save ~/.agents/interior_workspace_config.json
echo "[5/5] Writing ~/.agents/interior_workspace_config.json ..."
mkdir -p "${HOME}/.agents"
"$PY_BIN" - <<PYEOF
import json, os
from pathlib import Path
cfg = {
    "workspace_root": os.path.abspath("${INSTALL_ROOT}"),
    "projects_dir": os.path.abspath("${INSTALL_ROOT}/01_Projects"),
    "renders_dir": os.path.abspath("${INSTALL_ROOT}/02_Blender_Renders"),
    "exports_dir": os.path.abspath("${INSTALL_ROOT}/03_Client_Exports"),
    "temp_dir": os.path.abspath("${INSTALL_ROOT}/tmp"),
    "blender_exe": "${BLENDER_BIN}",
    "ffmpeg_exe": "${FFMPEG_BIN}",
    "python_exe": "${PY_BIN}",
    "proxy_url": "${PROXY_URL}",
    "user_token": "${USER_TOKEN}",
}
out = Path.home() / ".agents" / "interior_workspace_config.json"
out.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
print("Saved:", out)
PYEOF

echo "ECOSYSTEM_SETUP_COMPLETE! Next: run smoke_test_ecosystem.py"
