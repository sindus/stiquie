"""Note persistence: JSON, atomic writes, backup copy."""
import json
import os
import uuid
from pathlib import Path

DATA_DIR = Path(os.environ.get("STIQUIE_DIR", Path.home() / ".local/share/stiquie"))
DEFAULT_SIZE = (300, 300)


def new_note(x=None, y=None, w=DEFAULT_SIZE[0], h=DEFAULT_SIZE[1], text=""):
    return {"id": uuid.uuid4().hex, "x": x, "y": y, "w": w, "h": h, "text": text, "hidden": False}


def save(notes, path=None):
    path = Path(path or DATA_DIR / "notes.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(notes, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    if path.exists():
        os.replace(path, path.with_suffix(".bak"))
    os.replace(tmp, path)


def _read(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("invalid format")
    out = []
    for n in data:
        base = new_note()
        base.update({k: n[k] for k in base if k in n})
        out.append(base)
    return out


def load(path=None):
    """Load notes; if the file is corrupt, fall back to the .bak copy."""
    path = Path(path or DATA_DIR / "notes.json")
    for p in (path, path.with_suffix(".bak")):
        if p.exists():
            try:
                return _read(p)
            except (ValueError, OSError):
                continue
    return None

