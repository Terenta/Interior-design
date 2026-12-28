#!/usr/bin/env bash
set -euo pipefail

echo ""
echo "=========================================================="
echo "  Interior Design Pipeline Skill - macOS / Linux Installer"
echo "=========================================================="
echo ""

REPO_TAR="https://github.com/Terenta/Interior-design/archive/refs/heads/main.tar.gz"
SKILL_DEST="${HOME}/.agents/skills/interior-design-pipeline"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

echo "[1/4] Downloading skill from github.com/Terenta/Interior-design ..."
curl -fsSL "$REPO_TAR" -o "$TMP_DIR/repo.tar.gz"

echo "[2/4] Extracting skill into $SKILL_DEST ..."
tar -xzf "$TMP_DIR/repo.tar.gz" -C "$TMP_DIR"
EXTRACTED_ROOT="$(find "$TMP_DIR" -mindepth 1 -maxdepth 1 -type d | head -n 1)"
SKILL_SRC="$EXTRACTED_ROOT/skills/interior-design-pipeline"

if [ ! -f "$SKILL_SRC/SKILL.md" ]; then
  echo "ERROR: SKILL.md not found in downloaded archive!" >&2
  exit 1
fi

rm -rf "$SKILL_DEST"
mkdir -p "$(dirname "$SKILL_DEST")"
cp -R "$SKILL_SRC" "$SKILL_DEST"
chmod +x "$SKILL_DEST/scripts/"*.py "$SKILL_DEST/vds_proxy/manage_users.py" 2>/dev/null || true
echo "  Installed: $SKILL_DEST"

echo "[3/4] Checking Python dependencies ..."
if command -v python3 >/dev/null 2>&1; then
  read -r -p "Install/update Python packages (pillow, pymupdf, opencv-python, numpy)? [Y/n] " ans </dev/tty || ans="n"
  if [[ -z "$ans" || "$ans" =~ ^[Yy]$ ]]; then
    python3 -m pip install --upgrade --quiet -r "$EXTRACTED_ROOT/requirements.txt"
    echo "  Python dependencies ready."
  fi
else
  echo "  python3 not found (skipping pip install)."
fi

echo "[4/4] Optional: Connect to team MiniMax-H3 VDS Proxy"
echo "  (Press Enter to skip)"
read -r -p "INTERIOR_PROXY_URL (e.g. https://video-api.yourdomain.ru): " PROXY_URL </dev/tty || PROXY_URL=""
if [ -n "${PROXY_URL:-}" ]; then
  PROXY_URL="${PROXY_URL%/}"
  read -r -p "INTERIOR_USER_TOKEN: " USER_TOK </dev/tty || USER_TOK=""
  if [ -n "${USER_TOK:-}" ]; then
    SHELL_RC="${HOME}/.zshrc"
    [ -n "${BASH_VERSION:-}" ] && [ -f "${HOME}/.bashrc" ] && SHELL_RC="${HOME}/.bashrc"
    {
      echo ""
      echo "# Interior Design Pipeline MiniMax-H3 Proxy"
      echo "export INTERIOR_PROXY_URL=\"$PROXY_URL\""
      echo "export INTERIOR_USER_TOKEN=\"$USER_TOK\""
    } >> "$SHELL_RC"
    echo "  Saved to $SHELL_RC (restart terminal or run: source $SHELL_RC)"
    if curl -fsS -H "Authorization: Bearer $USER_TOK" "$PROXY_URL/me/balance" >/tmp/interior_bal.json 2>/dev/null; then
      echo "  Proxy connected! Balance: $(cat /tmp/interior_bal.json)"
      rm -f /tmp/interior_bal.json
    else
      echo "  Warning: could not verify /me/balance right now."
    fi
  fi
fi

echo ""
echo "DONE! Skill 'interior-design-pipeline' installed at $SKILL_DEST"
echo ""
