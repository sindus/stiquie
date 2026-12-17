#!/usr/bin/env bash
# Uninstall Stiquie:
#   curl -fsSL https://raw.githubusercontent.com/sindus/stiquie/main/uninstall.sh | bash
# To also delete your notes:
#   curl -fsSL https://raw.githubusercontent.com/sindus/stiquie/main/uninstall.sh | bash -s -- --purge
set -euo pipefail

APP_DIR="$HOME/.local/opt/stiquie"
DATA_DIR="$HOME/.local/share/stiquie"

pkill -f "$APP_DIR/stiquie.py" 2>/dev/null || true
rm -rf "$APP_DIR"
rm -f "$HOME/.local/bin/stiquie" \
      "$HOME/.local/share/applications/stiquie.desktop" \
      "$HOME/.config/autostart/stiquie.desktop"

if [ "${1:-}" = "--purge" ]; then
  rm -rf "$DATA_DIR"
  echo "Stiquie and all your notes have been deleted."
else
  echo "Stiquie is uninstalled. Your notes are kept in $DATA_DIR"
  echo "(add --purge to delete them too)."
fi
