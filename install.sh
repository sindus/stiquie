#!/usr/bin/env bash
# Install Stiquie: curl -fsSL https://raw.githubusercontent.com/sindus/stiquie/main/install.sh | bash
set -euo pipefail

REPO="sindus/stiquie"
BRANCH="main"
APP_DIR="$HOME/.local/opt/stiquie"
BIN="$HOME/.local/bin/stiquie"
DESKTOP="$HOME/.local/share/applications/stiquie.desktop"
AUTOSTART="$HOME/.config/autostart/stiquie.desktop"

command -v python3 >/dev/null || { echo "Error: python3 is required." >&2; exit 1; }
command -v curl >/dev/null || { echo "Error: curl is required." >&2; exit 1; }

if ! python3 -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk" 2>/dev/null; then
  echo "Missing dependencies. Install them, then run this again:" >&2
  echo "  sudo apt install python3-gi gir1.2-gtk-3.0 libayatana-appindicator3-1" >&2
  exit 1
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
echo "Downloading Stiquie..."
curl -fsSL "https://github.com/$REPO/archive/refs/heads/$BRANCH.tar.gz" | tar -xz -C "$tmp" --strip-components=1

pkill -f "$APP_DIR/stiquie.py" 2>/dev/null || true
mkdir -p "$APP_DIR" "$(dirname "$BIN")" "$(dirname "$DESKTOP")" "$(dirname "$AUTOSTART")"
cp "$tmp/stiquie.py" "$tmp/store.py" "$tmp/autostart.py" "$tmp/stiquie.svg" "$APP_DIR/"

cat > "$BIN" <<SH
#!/usr/bin/env bash
exec python3 "$APP_DIR/stiquie.py" "\$@"
SH
chmod +x "$BIN"

cat > "$DESKTOP" <<DESK
[Desktop Entry]
Type=Application
Name=Stiquie
Comment=Sticky notes for the desktop
Exec=$BIN
Icon=$APP_DIR/stiquie.svg
Categories=Utility;
Terminal=false
X-GNOME-Autostart-enabled=true
X-GNOME-Autostart-Delay=3
DESK
cp "$DESKTOP" "$AUTOSTART"

echo "Stiquie is installed. It will start at every login."
if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
  nohup "$BIN" >/dev/null 2>&1 &
  echo "Started."
else
  echo "Start it with: stiquie"
fi
