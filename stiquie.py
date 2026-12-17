#!/usr/bin/env python3
"""Stiquie: sticky notes for the desktop (GTK3, forced onto XWayland so that
window positions can be saved and restored under Wayland)."""
import os

os.environ.setdefault("GDK_BACKEND", "x11")

import sys
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

import ctypes
import autostart
import store

ICON = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stiquie.svg")

BG = "#fdea96"
CSS = f"""
window.note {{ background: {BG}; }}
.header {{ background: {BG}; }}
textview, textview text {{ background: {BG}; color: #000; font-size: 11pt; caret-color: #000; }}
scrolledwindow {{ background: {BG}; }}
.grip {{ color: #8a7a20; font-size: 11px; }}
"""


class Note(Gtk.Window):
    def __init__(self, app, data):
        super().__init__(application=app, type=Gtk.WindowType.TOPLEVEL)
        self.app, self.data = app, data
        self.get_style_context().add_class("note")
        self.set_decorated(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        self.set_default_size(data["w"], data["h"])
        self.set_size_request(120, 80)
        if data["x"] is not None:
            self.move(data["x"], data["y"])
        else:
            self.set_position(Gtk.WindowPosition.CENTER)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(box)

        # invisible top strip: drag it to move the note, right-click for the menu
        header = Gtk.EventBox()
        header.get_style_context().add_class("header")
        header.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        header.connect("button-press-event", self._drag)
        header.set_size_request(-1, 28)  # drag handle
        box.pack_start(header, False, False, 0)

        self.buf = Gtk.TextBuffer()
        self.buf.set_text(data["text"])
        self.buf.connect("changed", self._changed)
        tv = Gtk.TextView(buffer=self.buf, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        tv.connect("populate-popup", self._popup)
        self.tv = tv
        tv.set_left_margin(8)
        tv.set_right_margin(8)
        tv.set_top_margin(6)
        tv.set_bottom_margin(6)
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.add(tv)
        box.pack_start(sw, True, True, 0)

        # resize grip, bottom-right corner
        grip = Gtk.EventBox()
        grip.set_halign(Gtk.Align.END)
        grip.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        lbl = Gtk.Label(label="◢")
        lbl.get_style_context().add_class("grip")
        grip.add(lbl)
        grip.connect("button-press-event", self._resize)
        grip.connect("realize", lambda w: w.get_window().set_cursor(
            Gdk.Cursor.new_from_name(w.get_display(), "se-resize")))
        box.pack_start(grip, False, False, 0)

        self.connect("configure-event", self._configured)
        self.connect("map-event", lambda *_: (self.stick(), self.set_keep_below(True)))
        if not data["hidden"]:
            self.show_all()

    def _drag(self, w, ev):
        if ev.button == 1:
            self.begin_move_drag(ev.button, int(ev.x_root), int(ev.y_root), ev.time)
        elif ev.button == 3:
            menu = Gtk.Menu()
            self._add_items(menu)
            menu.popup_at_pointer(ev)
        return True

    def _add_items(self, menu):
        for label, cb in (("New note", lambda: self.app.create_note(near=self)),
                          ("Hide note", self.hide_note),
                          ("Delete note", self._delete)):
            item = Gtk.MenuItem(label=label)
            item.connect("activate", lambda *_, cb=cb: cb())
            menu.append(item)
            item.show()

    def _resize(self, w, ev):
        if ev.button == 1:
            self.begin_resize_drag(Gdk.WindowEdge.SOUTH_EAST, ev.button,
                                   int(ev.x_root), int(ev.y_root), ev.time)
        return True

    def _configured(self, w, ev):
        self.data["w"], self.data["h"] = self.get_size()
        self.data["x"], self.data["y"] = self.get_position()
        self.app.schedule_save()

    def _changed(self, buf):
        self.data["text"] = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        self.app.schedule_save()
        self.app.schedule_menu()

    def _popup(self, tv, menu):
        sep = Gtk.SeparatorMenuItem()
        menu.append(sep)
        sep.show()
        self._add_items(menu)

    def hide_note(self):
        self.data["hidden"] = True
        self.hide()
        self.app.changed()

    def show_note(self):
        self.data["hidden"] = False
        self.show_all()
        self.present()
        self.app.changed()

    def _delete(self):
        d = Gtk.MessageDialog(transient_for=self, modal=True,
                              message_type=Gtk.MessageType.QUESTION,
                              buttons=Gtk.ButtonsType.YES_NO,
                              text="Permanently delete this note?")
        ok = d.run() == Gtk.ResponseType.YES
        d.destroy()
        if ok:
            self.app.remove_note(self)


class Tray:
    """GNOME top bar icon (libayatana-appindicator via ctypes,
    because the gi typelib is not installed)."""

    def __init__(self):
        self.ind = None
        self.menu = None
        try:
            self.lib = ctypes.CDLL("libayatana-appindicator3.so.1")
            self.lib.app_indicator_new.restype = ctypes.c_void_p
            self.lib.app_indicator_new.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
            self.lib.app_indicator_set_status.argtypes = [ctypes.c_void_p, ctypes.c_int]
            self.lib.app_indicator_set_menu.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            self.ind = self.lib.app_indicator_new(b"stiquie", ICON.encode(), 0)
            self.lib.app_indicator_set_status(self.ind, 1)  # ACTIVE
        except OSError as e:
            print("tray icon unavailable:", e, file=sys.stderr)

    def set_menu(self, menu):
        if self.ind is None:
            return
        ptr = ctypes.pythonapi.PyCapsule_GetPointer
        ptr.restype = ctypes.c_void_p
        ptr.argtypes = [ctypes.py_object, ctypes.c_char_p]
        self.lib.app_indicator_set_menu(self.ind, ptr(menu.__gpointer__, None))
        self.menu = menu  # keep a reference


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.sindus.Stiquie",
                         flags=Gio.ApplicationFlags.FLAGS_NONE)
        self.notes = []  # list of Note
        self._timer = None
        self.tray = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.hold()  # stay alive even when every note is hidden
        prov = Gtk.CssProvider()
        prov.load_from_data(CSS.encode())
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        for d in store.load() or []:
            self.notes.append(Note(self, d))
        self.tray = Tray()
        if not self.notes:
            self.create_note()
        self.changed()

    def do_activate(self):
        # launching again: show every note (or create one)
        if not self.notes:
            self.create_note()
        self.show_all_notes()

    def do_shutdown(self):
        self.flush()
        Gtk.Application.do_shutdown(self)

    def show_all_notes(self):
        for n in self.notes:
            n.show_note()

    def hide_all_notes(self):
        for n in self.notes:
            n.hide_note()

    def create_note(self, near=None):
        d = store.new_note()
        if near is not None and near.data["x"] is not None:
            d["x"], d["y"] = near.data["x"] + 30, near.data["y"] + 30
        n = Note(self, d)
        self.notes.append(n)
        n.present()
        self.changed()

    def remove_note(self, note):
        self.notes.remove(note)
        note.destroy()
        self.changed()
        self.flush()

    def changed(self):
        self.schedule_save()
        self.rebuild_menu()

    def rebuild_menu(self):
        menu = Gtk.Menu()

        def add(label, cb):
            it = Gtk.MenuItem(label=label)
            it.connect("activate", lambda *_: cb())
            menu.append(it)

        add("New", self.create_note)
        menu.append(Gtk.SeparatorMenuItem())
        add("Show all", self.show_all_notes)
        add("Hide all", self.hide_all_notes)
        if self.notes:
            menu.append(Gtk.SeparatorMenuItem())
        for i, n in enumerate(self.notes, 1):
            first = (n.data["text"].strip().splitlines() or [""])[0][:30]
            add(f"{i}. {first}", n.show_note)
        menu.append(Gtk.SeparatorMenuItem())
        auto = Gtk.CheckMenuItem(label="Start at login")
        auto.set_active(autostart.is_enabled())
        auto.connect("toggled", lambda it: autostart.set_enabled(it.get_active()))
        menu.append(auto)
        add("Quit", self.quit)
        menu.show_all()
        if self.tray:
            self.tray.set_menu(menu)

    def schedule_save(self):
        if self._timer is None:
            self._timer = GLib.timeout_add(500, self._on_timer)

    def schedule_menu(self):
        if getattr(self, "_mtimer", None) is None:
            self._mtimer = GLib.timeout_add(1500, self._on_mtimer)

    def _on_mtimer(self):
        self._mtimer = None
        self.rebuild_menu()
        return False

    def _on_timer(self):
        self._timer = None
        return self.flush()

    def flush(self):
        if self._timer is not None:
            GLib.source_remove(self._timer)
            self._timer = None
        try:
            store.save([n.data for n in self.notes])
        except OSError as e:
            print("cannot save:", e, file=sys.stderr)
        return False


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
