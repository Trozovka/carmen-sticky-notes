"""Owns every note, the main window, the sticky notes, the icon next to the
clock, and saving.

`all_notes` is the full store: every note, as it is saved. A note is shown in
the main window, or as a sticky note in a small window of its own (`notes`
holds the sticky notes now open). Closing a window never removes a note; only
Delete does, and Undo brings it back.
"""

import time

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QSystemTrayIcon

from . import APP_NAME, icons
from .chrome import styled_menu
from .fonts import NOTE_FONT_SIZE
from .palette import DEFAULT_COLOR
from .storage import NoteStore

SAVE_DEBOUNCE_MS = 600
UNDO_MS = 8000  # how long "Note deleted. Undo" stays
RETRY_SAVE_MS = 5000  # a save that failed is tried again after this time
TRAY_HINT = "is still running. Click its icon next to the clock to open it again."


class NoteManager:
    def __init__(self, app, data_path=None, tray=True):
        """`data_path`: another notes file than the user's own (tests and trial runs).
        `tray`: False leaves the icon next to the clock for later (see build_tray)."""
        self.app = app
        self.store = NoteStore(data_path) if data_path is not None else NoteStore()
        self.notes = {}  # note_id -> open sticky note (NoteWindow)
        self.all_notes = {}  # note_id -> the note as it is saved
        self._dirty = set()  # sticky notes that changed since they were last copied into all_notes
        self._editor_dirty = False  # the same for the note shown in the main window
        self._pending_stickies = set()  # sticky notes of the last run, not opened yet
        self.settings = {}
        self.last_active_id = None
        self.main = None  # the main window, made when first shown
        self._panels = {}  # the small windows, made when first asked for
        self._quitting = False
        self._session_end = -1000.0  # Windows said it is shutting down, at this time

        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(SAVE_DEBOUNCE_MS)
        self._save_timer.timeout.connect(self._save_all)

        self._retry_timer = QTimer()  # after a save that failed
        self._retry_timer.setSingleShot(True)
        self._retry_timer.setInterval(RETRY_SAVE_MS)
        self._retry_timer.timeout.connect(self._save_all)

        # Deleted notes that Undo can still bring back, newest last:
        # (note dict, place in the store, was it a sticky note).
        self._deleted = []
        self._undo_bar = None
        self._undo_timer = QTimer()
        self._undo_timer.setSingleShot(True)
        self._undo_timer.setInterval(UNDO_MS)
        self._undo_timer.timeout.connect(self._forget_deleted)

        self.tray = None
        self._tray_menu = None
        if tray:
            self.build_tray()

    def build_tray(self):
        if self.tray is not None:
            return
        self.tray = QSystemTrayIcon(icons.app_icon())
        self.tray.setToolTip(APP_NAME)

        menu = styled_menu()
        self._tray_menu = menu
        new_action = QAction("New sticky note", menu)
        new_action.triggered.connect(self.create_sticky)
        menu.addAction(new_action)

        open_action = QAction(f"Open {APP_NAME}", menu)
        open_action.triggered.connect(lambda: self.show_main())
        menu.addAction(open_action)

        menu.addSeparator()
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    # ---------- startup ----------
    def load_all(self, show=True):
        """Reads the notes and shows the main window with the note used last.
        Sticky notes of the last run are opened by open_saved_stickies()."""
        stored = self.store.load()
        self.settings = stored["settings"]
        self.all_notes = {n["id"]: n for n in stored["notes"] if isinstance(n, dict) and "id" in n}
        self.last_active_id = stored["last_active_id"]
        self._pending_stickies = {nid for nid, n in self.all_notes.items() if n.get("sticky")}
        if not self.all_notes:
            self._new_note_data()  # the very first start: one empty note, ready to type in
        main = self._main_window()
        main.select(self._pick_note_to_open())
        main.refresh()
        if show:
            main.show_front()
            main.focus_note()
        return main

    def open_saved_stickies(self):
        """Opens the notes that were sticky notes when the program was last closed."""
        pending, self._pending_stickies = self._pending_stickies, set()
        for note_id in pending:
            if note_id in self.all_notes and note_id not in self.notes:
                self._add_note(note_id=note_id, data=self.all_notes[note_id], activate=False)
        if pending and self.main is not None:
            self.main.show_note_again(self.main.current_id())

    def _pick_note_to_open(self):
        if self.last_active_id and self.last_active_id in self.all_notes:
            return self.last_active_id
        if not self.all_notes:
            return None
        return max(self.all_notes.values(), key=lambda n: n.get("updated_at") or 0)["id"]

    # ---------- the main window ----------
    def _main_window(self):
        if self.main is None:
            from .main_window import MainWindow

            self.main = MainWindow(self)
            self.main.editor.changed.connect(self._on_editor_changed)
            self.main.restore_state(self.settings.get("main_window"))
        return self.main

    def show_main(self, note_id=None):
        """Shows the main window, with this note if one is given."""
        main = self._main_window()
        main.refresh()
        if note_id is not None:
            main.select(note_id)
        elif main.current_id() is None:
            main.select(self._pick_note_to_open())
        main.show_front()
        return main

    def main_closed(self):
        """The main window was closed. The program stays, next to the clock; say so once."""
        if self._quitting or self.tray is None or self.settings.get("tray_hint_shown"):
            return
        if self.tray.isVisible() and self.tray.supportsMessages():
            self.tray.showMessage(APP_NAME, f"{APP_NAME} {TRAY_HINT}", icons.app_icon(), 8000)
            self.set_setting("tray_hint_shown", True)

    def is_sticky(self, note_id) -> bool:
        return note_id in self.notes or note_id in self._pending_stickies

    def sticky_ids(self):
        return set(self.notes) | self._pending_stickies

    # ---------- creating / opening ----------
    def _new_note_data(self, **extra):
        import uuid

        data = {
            "id": str(uuid.uuid4()),
            "html": "",
            "text": "",
            "color": self.settings.get("default_color", DEFAULT_COLOR),
            "font_size": NOTE_FONT_SIZE,
            "font_v": 2,
            "always_on_top": True,
            "updated_at": time.time(),
            "pinned": False,
            "sticky": False,
        }
        data.update(extra)
        self.all_notes[data["id"]] = data
        return data

    def create_note(self):
        """A new, empty note for the main window. Returns its id."""
        self.flush()
        data = self._new_note_data()
        self.last_active_id = data["id"]
        self._schedule_save()
        return data["id"]

    def create_sticky(self):
        """A new, empty sticky note."""
        place = {}
        # Without a place of its own every new sticky note would open on the same
        # spot: step away from one that is open, so it is never hidden under it.
        origin = self.notes.get(self.last_active_id) or next(iter(self.notes.values()), None)
        if origin is not None:
            place = {"x": origin.x() + 28, "y": origin.y() + 28}
        data = self._new_note_data(**place)
        note = self._add_note(note_id=data["id"], data=data)
        if self.main is not None:
            self.main.refresh()
        return note

    def open_note(self, note_id):
        """Shows this note as a sticky note (it is opened as one if it is not yet)."""
        existing = self.notes.get(note_id)
        if existing is not None:
            existing.show()
            existing.raise_()
            existing.activateWindow()
            return existing
        return self.pop_out(note_id)

    def pop_out(self, note_id):
        """Takes a note out of the main window into a sticky note of its own."""
        if note_id in self.notes:
            return self.open_note(note_id)
        if note_id not in self.all_notes:
            return None
        self.flush()
        self._pending_stickies.discard(note_id)
        data = self.all_notes[note_id]
        if "x" not in data or "y" not in data:
            data = dict(data, **self._free_place())
        note = self._add_note(note_id=note_id, data=data)
        if self.main is not None:
            self.main.show_note_again(note_id)
        note.raise_()
        note.activateWindow()
        return note

    def _free_place(self):
        """Where a note that never was a sticky note opens: beside the list, stepping down for each one open."""
        step = 28 * (len(self.notes) % 8)
        if self.main is not None and self.main.isVisible():
            return {"x": self.main.x() + 120 + step, "y": self.main.y() + 120 + step}
        from .chrome import main_screen

        area = main_screen()
        return {"x": area.left() + 120 + step, "y": area.top() + 120 + step}

    def dock(self, note_id):
        """Closes the sticky note and shows the note in the main window."""
        window = self.notes.get(note_id)
        if window is not None:
            window.close()
        if note_id in self.all_notes:
            self.show_main(note_id).focus_note()

    def _add_note(self, note_id=None, data=None, activate=True):
        """Opens a sticky note window for this note."""
        from .note_window import NoteWindow

        note = NoteWindow(note_id=note_id, data=data)
        note.window_closed.connect(self._on_window_closed)
        note.changed.connect(lambda note_id=note.note_id: self._on_note_changed(note_id))
        note.new_note_requested.connect(self.create_sticky)
        note.notes_list_requested.connect(lambda note_id=note.note_id: self.show_main(note_id))
        note.delete_requested.connect(self.delete_note)
        self.notes[note.note_id] = note
        self.all_notes[note.note_id] = self._window_dict(note)
        if activate:
            self.last_active_id = note.note_id
        note.show()
        self._schedule_save()  # which notes are sticky notes is kept too
        return note

    @staticmethod
    def _window_dict(note):
        data = note.to_dict()
        data["sticky"] = True
        return data

    # ---------- closing / deleting ----------
    def _on_window_closed(self, note_id):
        self._sync(note_id)  # the window is still there at this moment; keep its last state
        self.notes.pop(note_id, None)
        if self._quitting or time.monotonic() - self._session_end < 120:
            return  # it stays a sticky note for the next start
        if note_id in self.all_notes:
            self.all_notes[note_id]["sticky"] = False
        self._schedule_save()
        if self.main is not None:
            self.main.show_note_again(note_id)

    def delete_note(self, note_id):
        """The note goes at once, with no question. "Note deleted. Undo" then
        stays for a few seconds and brings it back exactly as it was."""
        if note_id not in self.all_notes:
            return
        widget = self.notes.pop(note_id, None)
        self._dirty.discard(note_id)
        self._pending_stickies.discard(note_id)
        if widget is not None:
            self.all_notes[note_id] = self._window_dict(widget)  # the latest text, place and size
        elif self.main is not None and self.main.editor.note_id == note_id:
            self.all_notes[note_id] = self.main.editor.to_dict()
            self._editor_dirty = False
            self.main.editor.clear()
        place = list(self.all_notes).index(note_id)
        data = self.all_notes.pop(note_id)
        self._deleted.append((data, place, widget is not None))
        anchor = widget.geometry() if widget is not None else None
        if widget is not None:
            widget.close()
        if self.last_active_id == note_id:
            self.last_active_id = next(iter(self.all_notes), None)
        self._schedule_save()
        main_in_view = self.main is not None and self.main.isVisible()
        if self.main is not None:
            self.main.refresh()
            self.main.show_undo(True)
        self._undo_timer.start()
        if widget is not None or not main_in_view:
            self._show_undo_bar(anchor)

    def _show_undo_bar(self, anchor):
        if self._undo_bar is None:
            from .panels import UndoBar

            self._undo_bar = UndoBar(on_undo=self.undo_delete)
        self._undo_bar.show_at(anchor)

    def undo_delete(self):
        """Brings back the note deleted last. Returns its sticky note window, if it was one."""
        if not self._deleted:
            return None
        data, place, was_sticky = self._deleted.pop()
        items = list(self.all_notes.items())
        items.insert(min(place, len(items)), (data["id"], data))
        self.all_notes = dict(items)
        note = None
        if was_sticky:
            note = self._add_note(note_id=data["id"], data=data)
            self.all_notes[data["id"]] = data  # keep the saved copy untouched
        self._schedule_save()
        if self.main is not None:
            self.main.refresh()
            if not was_sticky:
                self.main.select(data["id"])
        if self._deleted:
            self._undo_timer.start()  # an earlier deleted note can still come back
        else:
            self._forget_deleted()
        return note

    def _forget_deleted(self):
        self._undo_timer.stop()
        self._deleted.clear()
        if self._undo_bar is not None:
            self._undo_bar.hide()
        if self.main is not None:
            self.main.show_undo(False)

    # ---------- autosave ----------
    def _on_note_changed(self, note_id):
        """A sticky note says something changed. It is only marked here; the note is read
        once, when the save runs, not on every key or every step of a resize."""
        if note_id not in self.notes:
            return
        self._dirty.add(note_id)
        self.last_active_id = note_id
        self._schedule_save()

    def _on_editor_changed(self):
        """The same for the note in the main window."""
        note_id = self.main.editor.note_id
        if note_id is None or note_id not in self.all_notes:
            return
        self._editor_dirty = True
        self.last_active_id = note_id
        self._schedule_save()

    def editor_left(self):
        """The main window is about to show another note; the one before is already copied."""
        self._editor_dirty = False

    def note_chosen(self, note_id):
        if note_id != self.last_active_id:
            self.last_active_id = note_id
            self._schedule_save()

    def _sync(self, note_id):
        note = self.notes.get(note_id)
        if note is not None and note_id in self._dirty and note_id in self.all_notes:
            self.all_notes[note_id] = self._window_dict(note)
        self._dirty.discard(note_id)

    def flush(self):
        """Copies every changed note that is open into all_notes."""
        for note_id in list(self._dirty):
            self._sync(note_id)
        if self._editor_dirty and self.main is not None:
            editor = self.main.editor
            if editor.note_id is not None and editor.note_id in self.all_notes:
                self.all_notes[editor.note_id] = editor.to_dict()
        self._editor_dirty = False

    def current_notes(self):
        self.flush()
        return self.all_notes

    def set_pinned(self, note_id, on):
        """Pinned notes stay at the top of the list."""
        if note_id not in self.all_notes:
            return
        self.flush()
        on = bool(on)
        self.all_notes[note_id]["pinned"] = on
        window = self.notes.get(note_id)
        if window is not None:
            window.set_pinned(on)
        if self.main is not None and self.main.editor.note_id == note_id:
            self.main.editor.set_pinned(on)
        self._schedule_save()
        if self.main is not None:
            self.main.refresh()

    def set_setting(self, key, value):
        if self.settings.get(key) != value:
            self.settings[key] = value
            self._schedule_save()

    def _schedule_save(self):
        self._save_timer.start()

    def _save_all(self):
        self.flush()
        try:
            self.store.save(list(self.all_notes.values()), self.last_active_id, self.settings)
        except OSError:
            # The disk is full, or the file cannot be written just now. Nothing is lost
            # from the program; say so and try again in a few seconds.
            if self.main is not None:
                self.main.refresh_if_changed()
                self.main.show_saved(False)
            if not self._quitting:
                self._retry_timer.start()
            return False
        if self.main is not None:
            self.main.refresh_if_changed()  # the list follows what was typed
            self.main.show_saved()
        return True

    # ---------- the small windows of the settings menu ----------
    def _panel(self, key, make):
        """These windows are not modal, on purpose: a modal window behind a pinned
        note would block the whole app with nothing to click."""
        panel = self._panels.get(key)
        if panel is None:
            panel = self._panels[key] = make()
        panel.show_front(near=self.main)
        return panel

    def show_how_to(self):
        from .panels import HowToPanel

        return self._panel("how_to", lambda: HowToPanel(self.store.path))

    def show_updates(self):
        from .panels import UpdatePanel

        panel = self._panel("updates", UpdatePanel)
        panel.check()
        return panel

    def show_suggest(self):
        from .panels import SuggestPanel

        return self._panel("suggest", SuggestPanel)

    def show_about(self):
        from .panels import AboutPanel

        return self._panel("about", AboutPanel)

    # ---------- tray ----------
    def _on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_main()

    def show_from_second_start(self):
        """The program was started again while it is already running: bring its windows to the front."""
        for window in list(self.notes.values()):
            window.show()
            window.raise_()
        self.show_main()

    def session_ending(self):
        """Windows is shutting down or signing out and will close every window.
        Save now; the sticky notes it closes stay sticky notes for the next start."""
        self._session_end = time.monotonic()
        if self.main is not None:
            self.main._keep_state()
        self._save_timer.stop()
        self._save_all()

    def shutdown(self):
        """The last save. Sticky notes that are open stay sticky notes for the next start."""
        if self._quitting:
            return
        self._quitting = True
        if self.main is not None:
            self.main._keep_state()
        self._save_timer.stop()
        self._save_all()
        self._save_timer.stop()

    def quit(self):
        self.shutdown()
        if self.tray is not None:
            self.tray.hide()  # or a dead icon stays in the notification area until the mouse passes over it
        self.app.quit()
