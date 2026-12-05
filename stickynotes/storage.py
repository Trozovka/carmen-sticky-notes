"""Local JSON persistence for notes and app settings — no cloud sync, no account, all on-disk."""

import json
import os
import shutil
import sys
import time
from pathlib import Path

DEFAULT_SETTINGS = {
    "default_color": "yellow",
}


def _default_data_path() -> Path:
    if getattr(sys, "frozen", False):
        # PyInstaller onefile: __file__ points into a temp extraction dir
        # that's wiped after each run, so notes must live somewhere durable.
        root = Path(os.environ.get("LOCALAPPDATA", Path.home()))
        base = root / "Simple Sticky Notes"
        base.mkdir(parents=True, exist_ok=True)
        new_file = base / "notes_data.json"
        # The app was called "Trozovka Notes" up to v1.3.1. Bring those notes over once;
        # the old file is left where it was, as a backup.
        old_file = root / "Trozovka Notes" / "notes_data.json"
        if not new_file.exists() and old_file.is_file():
            try:
                shutil.copy2(old_file, new_file)
            except OSError:
                pass
        return new_file
    return Path(__file__).resolve().parent.parent / "notes_data.json"


DATA_FILE = _default_data_path()


class NoteStore:
    """Persists every note ever created (`notes`), which one was last active,
    and app-wide settings — as one JSON document, since they're always
    read/written together."""

    def __init__(self, path: Path = DATA_FILE):
        self.path = path

    def _backup_path(self) -> Path:
        return self.path.with_name(self.path.name + ".bak")

    def _read(self, path: Path):
        return json.loads(path.read_text(encoding="utf-8"))

    def load(self):
        empty = {"notes": [], "last_active_id": None, "settings": dict(DEFAULT_SETTINGS)}
        if not self.path.is_file() and not self._backup_path().is_file():
            return empty
        try:
            raw = self._read(self.path)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            # The notes file cannot be read. Keep it aside so the next save does not
            # wipe it, then fall back to the last good copy.
            if self.path.is_file():
                try:
                    os.replace(self.path, self.path.with_name(f"{self.path.stem}.damaged-{int(time.time())}.json"))
                except OSError:
                    pass
            try:
                raw = self._read(self._backup_path())
            except (json.JSONDecodeError, OSError, UnicodeDecodeError):
                return empty

        if isinstance(raw, list):
            # Pre-existing format: a bare list of notes, no settings/last-active yet.
            return {"notes": raw, "last_active_id": None, "settings": dict(DEFAULT_SETTINGS)}

        settings = dict(DEFAULT_SETTINGS)
        settings.update(raw.get("settings") or {})
        return {
            "notes": raw.get("notes", []),
            "last_active_id": raw.get("last_active_id"),
            "settings": settings,
        }

    def save(self, notes, last_active_id, settings):
        payload = {
            "notes": notes,
            "last_active_id": last_active_id,
            "settings": settings,
        }
        # Write to a new file first and swap it in, so a crash or power cut in the
        # middle of a save never leaves half a file. The file before this save is
        # kept as the backup.
        text = json.dumps(payload, indent=2)
        tmp = self.path.with_name(self.path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        if self.path.is_file():
            try:
                shutil.copy2(self.path, self._backup_path())
            except OSError:
                pass
        os.replace(tmp, self.path)
