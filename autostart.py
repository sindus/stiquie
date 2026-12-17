"""Start-at-login toggle, backed by an XDG autostart .desktop file."""
import os
from pathlib import Path

DEFAULT_PATH = Path.home() / ".config/autostart/stiquie.desktop"
HERE = Path(__file__).resolve().parent


def is_enabled(path=DEFAULT_PATH):
    return Path(path).exists()


def set_enabled(enabled, path=DEFAULT_PATH):
    path = Path(path)
    if not enabled:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Stiquie\n"
        "Comment=Sticky notes for the desktop\n"
        f"Exec=python3 {HERE / 'stiquie.py'}\n"
        f"Icon={HERE / 'stiquie.svg'}\n"
        "Terminal=false\n"
        "X-GNOME-Autostart-enabled=true\n"
        "X-GNOME-Autostart-Delay=3\n"
    )
    os.replace(tmp, path)
