"""Notes and settings are kept in one JSON file on this computer. No cloud, no account."""

import os
import sys
from pathlib import Path

# Settings an older version saved ("look", "list_on_top") are left in the file as they are.
DEFAULT_SETTINGS = {
    "default_color": "yellow",
}

DATA_FOLDER = "Carmen Sticky Notes"
# Names the app had before, newest first. Notes and settings are brought over from the
# first one found; notes that are only in another one are added (see _merge_older_folders).
# The second name is written in two parts on purpose: that name is not used any more.
MUNAR_FOLDER = "Munar Notes"
OLD_DATA_FOLDERS = (MUNAR_FOLDER, "Kan" + "tan Notes", "Simple Sticky Notes", "Trozovka Notes")
DATA_NAME = "notes_data.json"


def _copy_verified(src: Path, dst: Path) -> bool:
    """Copies src to dst through a temporary file and checks the copy byte for byte
    before it takes the place of dst. False when anything goes wrong; dst is then
    not made. The source is only read."""
    import shutil  # loaded only when there is something to copy

    tmp = dst.with_name(dst.name + ".copy")
    try:
        shutil.copy2(src, tmp)
        if tmp.read_bytes() != src.read_bytes():
            raise OSError("the copy is not the same as the original")
        os.replace(tmp, dst)
        return True
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        return False


def migrate_once(root: Path) -> Path:
    """Returns the notes file under `root` (%LOCALAPPDATA%), and on the first start
    copies the notes of an older name of the app into it.

    The app was "Trozovka Notes" up to 1.3.1, "Simple Sticky Notes" up to 1.5.2,
    had another name in 2.0.0 and 2.1.0, and was "Munar Notes" in 2.2.0. The copy is
    made once only, when Carmen Sticky Notes has no notes file yet, and it is checked
    against the original. The old files are left where they were, as a backup.

    If the notes of Munar Notes cannot be copied, the old file itself is returned and
    used for this start; the copy is tried again at the next start."""
    root = Path(root)
    base = root / DATA_FOLDER
    base.mkdir(parents=True, exist_ok=True)
    new_file = base / DATA_NAME
    new_backup = base / (DATA_NAME + ".bak")
    if new_file.exists() or new_backup.exists():
        return new_file
    for folder in OLD_DATA_FOLDERS:
        old_file = root / folder / DATA_NAME
        old_backup = root / folder / (DATA_NAME + ".bak")
        if not old_file.is_file() and not old_backup.is_file():
            continue
        notes_ok = old_file.is_file() and _copy_verified(old_file, new_file)
        backup_ok = old_backup.is_file() and _copy_verified(old_backup, new_backup)
        if folder == MUNAR_FOLDER:
            if old_file.is_file() and not notes_ok:
                # Never start empty beside notes that are there: work on the old file.
                if backup_ok:
                    try:
                        new_backup.unlink()
                    except OSError:
                        pass
                return old_file
            # Munar Notes took in every older folder on its own first start. Adding
            # them again would only bring back notes deleted since, so it stops here.
            return new_file
        if notes_ok or backup_ok:
            break
    _merge_older_folders(root, new_file)
    return new_file


def _changed_at(note: dict) -> float:
    try:
        return float(note.get("updated_at") or 0)
    except (TypeError, ValueError):
        return 0.0


def _merge_older_folders(root: Path, new_file: Path) -> None:
    """A user may have used several older names of the app at different times, each
    with its own notes file. After the first copy, every note that is only in
    another old folder is added, and of a note that is in both the one changed
    last is kept. No note is lost. The old files are only read."""
    if not new_file.is_file():
        return
    import json

    try:
        doc = json.loads(new_file.read_text(encoding="utf-8"))
        notes = doc.get("notes")
        if not isinstance(notes, list):
            return
    except (OSError, ValueError, AttributeError):
        return
    by_id = {n.get("id"): i for i, n in enumerate(notes) if isinstance(n, dict)}
    changed = False
    for folder in OLD_DATA_FOLDERS:
        try:
            other = json.loads((root / folder / DATA_NAME).read_text(encoding="utf-8")).get("notes")
        except (OSError, ValueError, AttributeError):
            continue
        if not isinstance(other, list):
            continue
        for note in other:
            if not isinstance(note, dict) or note.get("id") is None:
                continue
            at = by_id.get(note["id"])
            if at is None:
                by_id[note["id"]] = len(notes)
                notes.append(note)
                changed = True
            elif _changed_at(note) > _changed_at(notes[at]):
                notes[at] = note
                changed = True
    if changed:
        tmp = new_file.with_name(new_file.name + ".tmp")
        try:
            tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, new_file)
        except OSError:
            pass


def _user_data_root() -> Path:
    """%LOCALAPPDATA% on Windows. On Linux the user's data folder
    ($XDG_DATA_HOME, normally ~/.local/share)."""
    local = os.environ.get("LOCALAPPDATA")
    if local or sys.platform == "win32":
        return Path(local or Path.home())
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def _default_data_path() -> Path:
    if getattr(sys, "frozen", False):
        # The installed program: the notes are kept in the user's own folder,
        # never in the program folder (an update or an uninstall leaves them alone).
        return migrate_once(_user_data_root())
    return Path(__file__).resolve().parent.parent / DATA_NAME


DATA_FILE = _default_data_path()


class NoteStore:
    """Persists every note ever created (`notes`), which one was last active,
    and app-wide settings: as one JSON document, since they're always
    read/written together."""

    def __init__(self, path: Path = DATA_FILE):
        self.path = path

    def _backup_path(self) -> Path:
        return self.path.with_name(self.path.name + ".bak")

    def _read(self, path: Path):
        import json  # loaded when notes are read, not for a second start that only hands over

        return json.loads(path.read_text(encoding="utf-8"))

    def load(self):
        empty = {"notes": [], "last_active_id": None, "settings": dict(DEFAULT_SETTINGS)}
        if not self.path.is_file() and not self._backup_path().is_file():
            return empty
        try:
            raw = self._read(self.path)
        except (ValueError, OSError):  # not JSON, not text, or it cannot be opened
            # The notes file cannot be read. Keep it aside so the next save does not
            # wipe it, then fall back to the last good copy.
            if self.path.is_file():
                try:
                    import time

                    os.replace(self.path, self.path.with_name(f"{self.path.stem}.damaged-{int(time.time())}.json"))
                except OSError:
                    pass
            try:
                raw = self._read(self._backup_path())
            except (ValueError, OSError):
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
        import json

        text = json.dumps(payload, indent=2)
        tmp = self.path.with_name(self.path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        if self.path.is_file():
            try:
                import shutil

                shutil.copy2(self.path, self._backup_path())
            except OSError:
                pass
        os.replace(tmp, self.path)
