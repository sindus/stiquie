import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import store


def test_roundtrip(tmp_path):
    p = tmp_path / "n.json"
    notes = [store.new_note(x=1, y=2, text="日本語 ✓ ü\nline")]
    store.save(notes, p)
    assert store.load(p) == notes


def test_missing_returns_none(tmp_path):
    assert store.load(tmp_path / "x.json") is None


def test_corrupt_falls_back_to_backup(tmp_path):
    p = tmp_path / "n.json"
    a = [store.new_note(text="a")]
    store.save(a, p)
    store.save([store.new_note(text="b")], p)  # a devient .bak
    p.write_text("{corrupt")
    assert store.load(p) == a


def test_no_tmp_left(tmp_path):
    p = tmp_path / "n.json"
    store.save([], p)
    assert not p.with_suffix(".tmp").exists()

