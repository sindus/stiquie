# Stiquie

Sticky notes (post-its) for your Ubuntu / GNOME desktop. Simple and bug-free: a note can be moved, resized and typed into, and everything is saved continuously.

## Features

- Several yellow notes on your desktop, restored at the same place after a reboot.
- Move: drag the top edge of a note. Resize: grip in the bottom-right corner.
- **Right-click** a note: new note, hide, delete (with confirmation).
- Top bar icon: new note, show all, hide all, list of notes, a **Start at login** checkbox, and **Quit**.
- Starts automatically at login (can be turned off from the top bar icon).
- Automatic saving (text, position, size) with atomic writes and a backup copy: no note is lost, even after a power cut.

## Requirements

Ubuntu (GNOME, Wayland or X11) with:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 libayatana-appindicator3-1
```

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/sindus/stiquie/main/install.sh | bash
```

The app starts right away, then at every login. To start it manually: `stiquie`.

## Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/sindus/stiquie/main/uninstall.sh | bash
```

Your notes are kept in `~/.local/share/stiquie/`. To delete them too:

```bash
curl -fsSL https://raw.githubusercontent.com/sindus/stiquie/main/uninstall.sh | bash -s -- --purge
```

## Data

Notes are stored in `~/.local/share/stiquie/notes.json` (backup copy: `notes.bak`).

## License

[MIT](LICENSE)

## Development

```bash
pip install pytest ruff
ruff check .
python3 -m pytest tests
python3 stiquie.py
```

The app forces the X11 backend (XWayland) so it can save and restore window positions, which Wayland does not allow.
