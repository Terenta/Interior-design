#!/usr/bin/env bash
# Autonomous macOS / Linux Ecosystem Bootstrapper for Interior Design Pipeline.
# - Installs Blender 4.5 LTS (numeric version sort on Linux / Homebrew on macOS) & verifies launch
# - Installs FFmpeg & verifies launch
# - Creates isolated Python venv (<InstallRoot>/venv), verifies Python >= 3.10, pip check & real imports
# - Stores optional VDS Proxy token ONLY in shell profile/env (never plaintext JSON)
# - Writes UTF-8 (no BOM) ~/.agents/interior_workspace_config.json with gpu_backend & recommended_blender_mode
set -euo pipefail

INSTALL_ROOT="${HOME}/InteriorEcosystem"
PROXY_URL=""
USER_TOKEN=""
NON_INTERACTIVE=0
USE_SYSTEM_PYTHON=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --install-root) INSTALL_ROOT="$2"; shift 2 ;;
    --proxy-url) PROXY_URL="$2"; shift 2 ;;
    --user-token) USER_TOKEN="$2"; shift 2 ;;
    --non-interactive) NON_INTERACTIVE=1; shift ;;
    --use-system-python) USE_SYSTEM_PYTHON=1; shift ;;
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
      echo "ERROR: Homebrew not found on macOS. Install Homebrew (https://brew.sh) or Blender 4.5 LTS first." >&2
      exit 1
    fi
  elif [[ "$OS_NAME" == "Linux" && "$ARCH_NAME" == "x86_64" ]]; then
    echo "  Resolving latest official Blender 4.5 LTS Linux tarball ..."
    LATEST_TAR="$(curl -fsSL https://download.blender.org/release/Blender4.5/ | grep -oE 'blender-4\.5\.[0-9]+-linux-x64\.tar\.xz' | sort -V | tail -n 1)"
    if [[ -z "$LATEST_TAR" ]]; then
      echo "ERROR: Could not resolve Blender 4.5 LTS Linux tarball!" >&2
      exit 1
    fi
    curl -fsSL "https://download.blender.org/release/Blender4.5/$LATEST_TAR" -o "$INSTALL_ROOT/tmp/$LATEST_TAR"
    rm -rf "$INSTALL_ROOT/Blender4.5" && mkdir -p "$INSTALL_ROOT/Blender4.5"
    tar -xJf "$INSTALL_ROOT/tmp/$LATEST_TAR" -C "$INSTALL_ROOT/Blender4.5" --strip-components=1
    rm -f "$INSTALL_ROOT/tmp/$LATEST_TAR"
    BLENDER_BIN="$INSTALL_ROOT/Blender4.5/blender"
  else
    echo "ERROR: Unsupported OS/arch for auto-Blender download: $OS_NAME/$ARCH_NAME" >&2
    exit 1
  fi
fi
"$BLENDER_BIN" --version | head -n 1

# 2. FFmpeg
echo "[2/5] Checking FFmpeg ..."
FFMPEG_BIN="$(command -v ffmpeg || true)"
if [[ -z "$FFMPEG_BIN" ]]; then
  if [[ "$OS_NAME" == "Darwin" ]] && command -v brew >/dev/null 2>&1; then
    brew install ffmpeg
  elif command -v apt-get >/dev/null 2>&1 && command -v sudo >/dev/null 2>&1; then
    sudo apt-get update -y && sudo apt-get install -y ffmpeg
  else
    echo "ERROR: FFmpeg not found and no supported package manager available." >&2
    exit 1
  fi
  FFMPEG_BIN="$(command -v ffmpeg || true)"
fi
if [[ -z "$FFMPEG_BIN" ]]; then
  echo "ERROR: FFmpeg installation failed!" >&2
  exit 1
fi
"$FFMPEG_BIN" -version | head -n 1

# 3. Python >= 3.10 + isolated venv + strict verification
echo "[3/5] Checking Python >= 3.10 & isolated virtual environment ..."
BASE_PY="$(command -v python3 || command -v python || true)"
if [[ -z "$BASE_PY" ]]; then
  echo "ERROR: Python 3.10+ not found in PATH! Install Python 3.10+ first." >&2
  exit 1
fi
"$BASE_PY" -c "import sys; assert sys.version_info >= (3, 10), f'Need Python >= 3.10, got {sys.version}'"

PY_BIN="$BASE_PY"
if [[ "$USE_SYSTEM_PYTHON" -eq 0 ]]; then
  VENV_DIR="$INSTALL_ROOT/venv"
  if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    "$BASE_PY" -m venv "$VENV_DIR"
  fi
  PY_BIN="$VENV_DIR/bin/python"
fi

export TMPDIR="$INSTALL_ROOT/tmp"
"$PY_BIN" -m pip install --no-cache-dir --quiet pillow pymupdf opencv-python numpy requests
"$PY_BIN" -m pip check
"$PY_BIN" -c "import PIL, fitz, cv2, numpy, requests; print('IMPORTS_VERIFIED_OK')"

# 4. Optional VDS Proxy (masked token input, saved ONLY to shell rc, never plaintext JSON)
echo "[4/5] Optional VDS Proxy setup ..."
if [[ "$NON_INTERACTIVE" -eq 0 && -z "$PROXY_URL" ]]; then
  read -r -p "INTERIOR_PROXY_URL (Enter to skip): " PROXY_URL </dev/tty || PROXY_URL=""
  if [[ -n "$PROXY_URL" ]]; then
    read -r -s -p "INTERIOR_USER_TOKEN (hidden): " USER_TOKEN </dev/tty || USER_TOKEN=""
    echo ""
  fi
fi
PROXY_URL="${PROXY_URL%/}"
TOKEN_CONFIGURED="False"
if [[ -n "$PROXY_URL" && -n "$USER_TOKEN" ]]; then
  SHELL_RC="${HOME}/.zshrc"
  [[ -n "${BASH_VERSION:-}" && -f "${HOME}/.bashrc" ]] && SHELL_RC="${HOME}/.bashrc"
  {
    echo ""
    echo "# Interior Design Pipeline MiniMax-H3 Proxy"
    echo "export INTERIOR_PROXY_URL=\"$PROXY_URL\""
    echo "export INTERIOR_USER_TOKEN=\"$USER_TOKEN\""
  } >> "$SHELL_RC"
  chmod 600 "$SHELL_RC" 2>/dev/null || true
  TOKEN_CONFIGURED="True"
  echo "  Saved proxy variables to $SHELL_RC (token NOT written to JSON)."
fi

# 5. Detect GPU & save UTF-8 ~/.agents/interior_workspace_config.json
echo "[5/5] Writing ~/.agents/interior_workspace_config.json ..."
mkdir -p "${HOME}/.agents"
"$PY_BIN" - <<PYEOF
import json, os, platform, subprocess
from pathlib import Path

gpu_backend, gpu_count, rec_mode = "CPU", 0, "schematic"
try:
    out = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True, timeout=5)
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    gpu_count = len(lines)
    if gpu_count > 0:
        has_rtx = any(k in " ".join(lines).lower() for k in ("rtx", "ada", "l40", "a100", "h100"))
        gpu_backend = "OPTIX" if has_rtx else "CUDA"
        rec_mode = "photoreal"
except Exception:
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        gpu_backend, gpu_count, rec_mode = "METAL", 1, "photoreal"

bpath = "${BLENDER_BIN}"
oidn_dir = ""
if bpath:
    bdir = os.path.dirname(os.path.abspath(bpath))
    for sub in ("lib", os.path.join("..", "Resources", "lib")):
        cand = os.path.normpath(os.path.join(bdir, sub))
        if os.path.isdir(cand) and any("openimagedenoise" in f.lower() for f in os.listdir(cand)):
            oidn_dir = cand
            break

cfg = {
    "workspace_root": os.path.abspath("${INSTALL_ROOT}"),
    "projects_dir": os.path.abspath("${INSTALL_ROOT}/01_Projects"),
    "renders_dir": os.path.abspath("${INSTALL_ROOT}/02_Blender_Renders"),
    "exports_dir": os.path.abspath("${INSTALL_ROOT}/03_Client_Exports"),
    "temp_dir": os.path.abspath("${INSTALL_ROOT}/tmp"),
    "blender_exe": bpath,
    "oidn_dir": oidn_dir,
    "ffmpeg_exe": "${FFMPEG_BIN}",
    "python_exe": "${PY_BIN}",
    "gpu_backend": gpu_backend,
    "gpu_count": gpu_count,
    "recommended_blender_mode": rec_mode,
    "proxy_url": "${PROXY_URL}",
    "token_configured": ${TOKEN_CONFIGURED},
}
out_p = Path.home() / ".agents" / "interior_workspace_config.json"
out_p.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
print(f"Saved: {out_p} (GPU={gpu_backend} x{gpu_count}, mode={rec_mode})")
PYEOF

echo "ECOSYSTEM_SETUP_COMPLETE! Next: run smoke_test_ecosystem.py"
