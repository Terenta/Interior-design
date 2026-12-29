#!/usr/bin/env bash
set -euo pipefail

echo ""
echo "=================================================================="
echo "  Interior Design Ecosystem — macOS / Linux 1-Command Installer"
echo "  Skills: interior-design-pipeline + interior-workspace-setup"
echo "=================================================================="
echo ""

REPO_TAR="https://github.com/Terenta/Interior-design/archive/refs/heads/main.tar.gz"
SKILLS_ROOT="${HOME}/.agents/skills"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

echo "[1/3] Downloading skills from github.com/Terenta/Interior-design ..."
curl -fsSL "$REPO_TAR" -o "$TMP_DIR/repo.tar.gz"

echo "[2/3] Validating archive & safely installing BOTH skills into $SKILLS_ROOT ..."
tar -xzf "$TMP_DIR/repo.tar.gz" -C "$TMP_DIR"
EXTRACTED_ROOT="$(find "$TMP_DIR" -mindepth 1 -maxdepth 1 -type d | head -n 1)"

if [ -z "$EXTRACTED_ROOT" ]; then
  echo "ERROR: Extracted archive root directory not found!" >&2
  exit 1
fi

# Validate BOTH skills BEFORE modifying existing installations
for SKILL_NAME in interior-design-pipeline interior-workspace-setup; do
  SRC="$EXTRACTED_ROOT/skills/$SKILL_NAME"
  if [ ! -f "$SRC/SKILL.md" ] || [ ! -d "$SRC/scripts" ]; then
    echo "ERROR: Invalid skill package '$SKILL_NAME': missing SKILL.md or scripts/!" >&2
    exit 1
  fi
done

mkdir -p "$SKILLS_ROOT"
for SKILL_NAME in interior-design-pipeline interior-workspace-setup; do
  SRC="$EXTRACTED_ROOT/skills/$SKILL_NAME"
  DST="$SKILLS_ROOT/$SKILL_NAME"
  BAK="${DST}.bak-$$"
  PRESERVE_DIR="$TMP_DIR/preserve_${SKILL_NAME}"
  mkdir -p "$PRESERVE_DIR"

  # Preserve local vds_proxy runtime secrets & SQLite database if present
  if [ -d "$DST/vds_proxy" ]; then
    [ -f "$DST/vds_proxy/.env" ] && mkdir -p "$PRESERVE_DIR/vds_proxy" && cp -p "$DST/vds_proxy/.env" "$PRESERVE_DIR/vds_proxy/.env"
    [ -d "$DST/vds_proxy/data" ] && mkdir -p "$PRESERVE_DIR/vds_proxy" && cp -Rp "$DST/vds_proxy/data" "$PRESERVE_DIR/vds_proxy/data"
  fi

  if [ -d "$DST" ]; then
    mv "$DST" "$BAK"
  fi

  if cp -R "$SRC" "$DST" && [ -f "$DST/SKILL.md" ]; then
    if [ -f "$PRESERVE_DIR/vds_proxy/.env" ]; then
      cp -p "$PRESERVE_DIR/vds_proxy/.env" "$DST/vds_proxy/.env"
      echo "  Preserved local file: vds_proxy/.env"
    fi
    if [ -d "$PRESERVE_DIR/vds_proxy/data" ]; then
      cp -Rp "$PRESERVE_DIR/vds_proxy/data" "$DST/vds_proxy/data"
      echo "  Preserved local folder: vds_proxy/data"
    fi
    rm -rf "$BAK"
    chmod +x "$DST/scripts/"*.py "$DST/scripts/"*.sh 2>/dev/null || true
    echo "  Installed: $DST"
  else
    echo "ERROR: Copy failed for $SKILL_NAME; rolling back..." >&2
    rm -rf "$DST"
    [ -d "$BAK" ] && mv "$BAK" "$DST"
    exit 1
  fi
done
chmod +x "$SKILLS_ROOT/interior-design-pipeline/vds_proxy/manage_users.py" 2>/dev/null || true

echo "[3/3] Full Ecosystem Setup (Blender 4.5 LTS + FFmpeg + Python venv + Workspace)"
echo "  Tip: You can run it right now OR simply tell your AI agent:"
echo "       'Разверни рабочую среду для дизайна интерьеров'"
read -r -p "Run autonomous ecosystem setup right now? [Y/n] " ans </dev/tty || ans="n"
if [[ -z "$ans" || "$ans" =~ ^[Yy]$ ]]; then
  bash "$SKILLS_ROOT/interior-workspace-setup/scripts/install_ecosystem.sh"
  PY_BIN="$(python3 -c "import json; from pathlib import Path; p=Path.home()/'.agents'/'interior_workspace_config.json'; print(json.loads(p.read_text(encoding='utf-8-sig')).get('python_exe',''))" 2>/dev/null || command -v python3 || true)"
  if [ -z "$PY_BIN" ] || [ ! -x "$PY_BIN" ]; then
    echo "ERROR: Python executable not found for smoke test!" >&2
    exit 1
  fi
  "$PY_BIN" "$SKILLS_ROOT/interior-workspace-setup/scripts/smoke_test_ecosystem.py"
fi

echo ""
echo "DONE! Installed BOTH skills into $SKILLS_ROOT:"
echo "  1) interior-workspace-setup"
echo "  2) interior-design-pipeline"
echo ""
