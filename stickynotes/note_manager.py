"""Owns every note (open or not), the tray icon, and debounced autosave.

Persistence model: `all_notes` is the full, durable store: every note ever
created, whether or not it currently has an open window. `notes` tracks only
the windows currently shown. Closing a window removes it from `notes` but
never touches `all_notes`, so a note's content survives closing it and
surviving a restart; only an explicit delete removes it from `all_notes`.
"""

from PySide6.QtCore import QTimer
from PySide6.QtGui import QAction, QGuiApplication
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from . import APP_NAME, icons, theme
from .note_window import NoteWindow
from .palette import DEFAULT_COLOR
from .panels import AboutPanel, HowToPanel, LookPanel, NotesListPanel, SuggestPanel, UndoBar, UpdatePanel
from .storage import NoteStore

SAVE_DEBOUNCE_MS = 600
UNDO_MS = 8000  # how long "Note deleted. Undo" stays


class NoteManager:
    def __init__(self, app, data_path=None):
        """`data_path`: another notes file than the user's own (tests and trial runs)."""
        self.app = app
        self.store = NoteStore(data_path) if data_path is not None else NoteStore()
        self.notes = {}  # note_id -> open NoteWindow
        self.all_notes = {}  # note_id -> persisted note dict (open or closed)
        self._dirty = set()  # open notes that changed since they were last copied into all_notes
        self.settings = {}
        self.last_active_id = None
        self._notes_list = None
        self._panels = {}  # the other windows, made when first asked for
        self.tokens = theme.tokens_for(theme.DEFAULT_LOOK)

        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(SAVE_DEBOUNCE_MS)
        self._save_timer.timeout.connect(self._save_all)

        # Deleted notes that Undo can still bring back, newest last:
        # (note dict, place in the list, was its window open).
        self._deleted = []
        self._undo_bar = None
        self._undo_timer = QTimer()
        self._undo_timer.setSingleShot(True)
        self._undo_timer.setInterval(UNDO_MS)
        self._undo_timer.timeout.connect(self._forget_deleted)

        self._build_tray()
        hints = QGuiApplication.styleHints()
        if hasattr(hints, "colorSchemeChanged"):
            # "Same as Windows": follow when the user switches Windows between light and dark.
            hints.colorSchemeChanged.connect(lambda *_: self.apply_look())

    def _build_tray(self):
        self.tray = QSystemTrayIcon(icons.app_icon())
        self.tray.setToolTip(APP_NAME)

        menu = QMenu()
        self._tray_menu = menu
        new_action = QAction("New Note", menu)
        new_action.triggered.connect(self.create_note)
        menu.addAction(new_action)

        list_action = QAction("Notes List", menu)
        list_action.triggered.connect(self.show_notes_list)
        menu.addAction(list_action)

        menu.addSeparator()
        quit_action = QAction("Quit", menu)
        quit_action.triggered.connect(self.quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    # ---------- startup ----------
    def load_all(self):
        stored = self.store.load()
        self.settings = stored["settings"]
        self.all_notes = {n["id"]: n for n in stored["notes"] if "id" in n}
        self.last_active_id = stored["last_active_id"]
        self.apply_look()

        open_id = self._pick_note_to_open()
        if open_id is None:
            self.create_note()
            return
        self._add_note(note_id=open_id, data=self.all_notes[open_id])

    def _pick_note_to_open(self):
        if self.last_active_id and self.last_active_id in self.all_notes:
            return self.last_active_id
        if not self.all_notes:
            return None
        return max(self.all_notes.values(), key=lambda n: n.get("updated_at", 0))["id"]

    # ---------- creating / opening ----------
    def create_note(self):
        color = self.settings.get("default_color", DEFAULT_COLOR)
        data = {"color": color}
        # Without an explicit position, Qt places every new note at the same
        # default spot: cascade from whatever's currently open so a new
        # note doesn't spawn invisibly stacked under an existing one.
        origin = self.notes.get(self.last_active_id) or next(iter(self.notes.values()), None)
        if origin is not None:
            data["x"] = origin.x() + 28
            data["y"] = origin.y() + 28
        self._add_note(data=data)

    def open_note(self, note_id):
        existing = self.notes.get(note_id)
        if existing is not None:
            existing.show()
            existing.raise_()
            existing.activateWindow()
            return
        data = self.all_notes.get(note_id)
        if data is not None:
            self._add_note(note_id=note_id, data=data)

    def _add_note(self, note_id=None, data=None):
        note = NoteWindow(note_id=note_id, data=data)
        note.set_menu_theme(self.tokens)
        note.window_closed.connect(self._on_window_closed)
        note.changed.connect(lambda note_id=note.note_id: self._on_note_changed(note_id))
        note.new_note_requested.connect(self.create_note)
        note.notes_list_requested.connect(self.show_notes_list)
        note.delete_requested.connect(self.delete_note)
        self.notes[note.note_id] = note
        self.all_notes[note.note_id] = note.to_dict()
        self.last_active_id = note.note_id
        note.show()
        self._schedule_save()  # which note is open is kept too
        return note

    # ---------- closing / deleting ----------
    def _on_window_closed(self, note_id):
        self._sync(note_id)  # the window is still there at this moment; keep its last state
        self.notes.pop(note_id, None)
        self._schedule_save()

    def delete_note(self, note_id):
        """The note goes at once, with no question. "Note deleted. Undo" then
        stays for a few seconds and brings it back exactly as it was."""
        if note_id not in self.all_notes:
            return
        widget = self.notes.pop(note_id, None)
        self._dirty.discard(note_id)
        if widget is not None:
            self.all_notes[note_id] = widget.to_dict()  # the latest text, place and size
        place = list(self.all_notes).index(note_id)
        data = self.all_notes.pop(note_id)
        self._deleted.append((data, place, widget is not None))
        anchor = widget.geometry() if widget is not None else None
        if anchor is None and self._notes_list is not None and self._notes_list.isVisible():
            anchor = self._notes_list.geometry()
        if widget is not None:
            widget.close()
        if self.last_active_id == note_id:
            self.last_active_id = next(iter(self.all_notes), None)
        self._schedule_save()
        self._show_undo_bar(anchor)

    def _show_undo_bar(self, anchor):
        if self._undo_bar is None:
            self._undo_bar = UndoBar(on_undo=self.undo_delete)
        self._undo_bar.show_at(anchor)
        self._undo_timer.start()

    def undo_delete(self):
        if not self._deleted:
            return None
        data, place, was_open = self._deleted.pop()
        items = list(self.all_notes.items())
        items.insert(min(place, len(items)), (data["id"], data))
        self.all_notes = dict(items)
        note = None
        if was_open:
            note = self._add_note(note_id=data["id"], data=data)
            self.all_notes[data["id"]] = data  # keep the saved copy untouched
        self._schedule_save()
        if self._notes_list is not None and self._notes_list.isVisible():
            self._notes_list.refresh()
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

    # ---------- autosave ----------
    def _on_note_changed(self, note_id):
        """A note says something changed. It is only marked here; the note is read
        once, when the save runs, not on every key or every step of a resize."""
        if note_id not in self.notes:
            return
        self._dirty.add(note_id)
        self.last_active_id = note_id
        self._schedule_save()

    def _sync(self, note_id):
        note = self.notes.get(note_id)
        if note is not None and note_id in self._dirty and note_id in self.all_notes:
            self.all_notes[note_id] = note.to_dict()
        self._dirty.discard(note_id)

    def flush(self):
        """Copies every changed open note into all_notes."""
        for note_id in list(self._dirty):
            self._sync(note_id)

    def current_notes(self):
        self.flush()
        return self.all_notes

    def _schedule_save(self):
        self._save_timer.start()

    def _save_all(self):
        self.flush()
        self.store.save(list(self.all_notes.values()), self.last_active_id, self.settings)
        if self._notes_list is not None and self._notes_list.isVisible():
            self._notes_list.refresh_if_changed()  # an open list follows what was typed

    # ---------- look: day / night ----------
    def apply_look(self):
        self.tokens = theme.tokens_for(self.settings.get("look", theme.DEFAULT_LOOK))
        self._tray_menu.setStyleSheet(theme.menu_qss(self.tokens))
        for window in [self._notes_list, self._undo_bar, *self._panels.values()]:
            if window is not None:
                window.apply_theme(self.tokens)
        for note in self.notes.values():
            note.set_menu_theme(self.tokens)

    def _on_settings_changed(self, changes):
        self.settings.update(changes)
        if "look" in changes:
            self.apply_look()
        self._schedule_save()

    # ---------- notes list and the windows of its settings menu ----------
    def show_notes_list(self):
        if self._notes_list is None:
            self._notes_list = NotesListPanel(
                get_notes=self.current_notes,
                on_open=self.open_note,
                on_new=self.create_note,
                on_delete=self.delete_note,
                actions={
                    "how_to": self.show_how_to,
                    "look": self.show_look,
                    "updates": self.show_updates,
                    "suggest": self.show_suggest,
                    "about": self.show_about,
                },
                on_top=bool(self.settings.get("list_on_top", True)),
                on_pin_changed=lambda on: self._on_settings_changed({"list_on_top": on}),
            )
            self._notes_list.apply_theme(self.tokens)
        self._notes_list.refresh()
        self._notes_list.show_front()
        return self._notes_list

    def _panel(self, key, make):
        """These windows are not modal, on purpose: a modal window behind a pinned
        note would block the whole app with nothing to click."""
        panel = self._panels.get(key)
        if panel is None:
            panel = self._panels[key] = make()
            panel.apply_theme(self.tokens)
        panel.show_front(near=self._notes_list)
        return panel

    def show_how_to(self):
        return self._panel("how_to", lambda: HowToPanel(self.store.path))

    def show_look(self):
        panel = self._panel("look", lambda: LookPanel(self.settings, on_change=self._on_settings_changed))
        panel.sync(self.settings)
        return panel

    def show_updates(self):
        panel = self._panel("updates", UpdatePanel)
        panel.check()
        return panel

    def show_suggest(self):
        return self._panel("suggest", SuggestPanel)

    def show_about(self):
        return self._panel("about", AboutPanel)

    # ---------- tray ----------
    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_notes_list()

    def show_from_second_start(self):
        """The program was started again while it is already running: bring the notes to the front."""
        if not self.notes:
            note_id = self._pick_note_to_open()
            if note_id is not None:
                self.open_note(note_id)
            else:
                self.create_note()
        for window in list(self.notes.values()):
            window.show()
            window.raise_()
            window.activateWindow()

    def quit(self):
        self._save_timer.stop()
        self._save_all()
        self.tray.hide()  # or a dead icon stays in the notification area until the mouse passes over it
        self.app.quit()
