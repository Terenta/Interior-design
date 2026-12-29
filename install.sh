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

echo "[2/3] Installing BOTH skills into $SKILLS_ROOT ..."
tar -xzf "$TMP_DIR/repo.tar.gz" -C "$TMP_DIR"
EXTRACTED_ROOT="$(find "$TMP_DIR" -mindepth 1 -maxdepth 1 -type d | head -n 1)"

mkdir -p "$SKILLS_ROOT"
for SKILL_NAME in interior-design-pipeline interior-workspace-setup; do
  SRC="$EXTRACTED_ROOT/skills/$SKILL_NAME"
  DST="$SKILLS_ROOT/$SKILL_NAME"
  if [ ! -f "$SRC/SKILL.md" ]; then
    echo "ERROR: SKILL.md not found for $SKILL_NAME!" >&2
    exit 1
  fi
  rm -rf "$DST"
  cp -R "$SRC" "$DST"
  chmod +x "$DST/scripts/"*.py "$DST/scripts/"*.sh 2>/dev/null || true
  echo "  Installed: $DST"
done
chmod +x "$SKILLS_ROOT/interior-design-pipeline/vds_proxy/manage_users.py" 2>/dev/null || true

echo "[3/3] Full Ecosystem Setup (Blender 4.5 LTS + FFmpeg + Python + Workspace)"
echo "  Tip: You can run it right now OR simply tell your AI agent:"
echo "       'Разверни рабочую среду для дизайна интерьеров'"
read -r -p "Run autonomous ecosystem setup right now? [Y/n] " ans </dev/tty || ans="n"
if [[ -z "$ans" || "$ans" =~ ^[Yy]$ ]]; then
  bash "$SKILLS_ROOT/interior-workspace-setup/scripts/install_ecosystem.sh"
  if command -v python3 >/dev/null 2>&1; then
    python3 "$SKILLS_ROOT/interior-workspace-setup/scripts/smoke_test_ecosystem.py"
  fi
fi

echo ""
echo "DONE! Installed BOTH skills into $SKILLS_ROOT:"
echo "  1) interior-workspace-setup"
echo "  2) interior-design-pipeline"
echo ""
