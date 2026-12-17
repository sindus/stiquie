import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import autostart


def test_toggle(tmp_path):
    p = tmp_path / "sub" / "stiquie.desktop"
    assert not autostart.is_enabled(p)
    autostart.set_enabled(True, p)
    assert autostart.is_enabled(p)
    text = p.read_text()
    assert "Exec=python3 " in text and "stiquie.py" in text
    assert "X-GNOME-Autostart-enabled=true" in text
    autostart.set_enabled(False, p)
    assert not autostart.is_enabled(p)


def test_disable_when_absent(tmp_path):
    autostart.set_enabled(False, tmp_path / "none.desktop")
