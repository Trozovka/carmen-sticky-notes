"""Saving must never lose notes: run with `python tests/test_storage_safety.py` (no Qt needed)."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stickynotes.storage import NoteStore  # noqa: E402

checks = 0


def check(cond, what):
    global checks
    assert cond, what
    checks += 1


with tempfile.TemporaryDirectory() as d:
    path = Path(d) / "notes_data.json"
    store = NoteStore(path)

    check(store.load()["notes"] == [], "no file: empty start")

    store.save([{"id": "a", "html": "first"}], "a", {"default_color": "yellow"})
    check(store.load()["notes"][0]["html"] == "first", "first save reads back")
    check(not path.with_name("notes_data.json.tmp").exists(), "no temp file left behind")

    store.save([{"id": "a", "html": "second"}], "a", {"default_color": "yellow"})
    bak = path.with_name("notes_data.json.bak")
    check(bak.is_file(), "backup of the save before exists")
    check(json.loads(bak.read_text(encoding="utf-8"))["notes"][0]["html"] == "first", "backup holds the earlier notes")

    # A half-written or damaged file: the notes come back from the backup, and the
    # damaged file is kept aside instead of being overwritten.
    path.write_text('{"notes": [{"id": "a", "html": "sec', encoding="utf-8")
    loaded = store.load()
    check(loaded["notes"][0]["html"] == "first", "damaged file: last good copy is used")
    check(len(list(Path(d).glob("notes_data.damaged-*.json"))) == 1, "damaged file kept aside")

    # Main file missing but backup present (for example a failed swap).
    store.save([{"id": "b", "html": "third"}], "b", {})
    store.save([{"id": "b", "html": "fourth"}], "b", {})
    path.unlink()
    check(store.load()["notes"][0]["html"] == "third", "missing file: backup is used")

    # Both unreadable: empty, no crash.
    path.write_text("not json", encoding="utf-8")
    bak.write_text("not json", encoding="utf-8")
    check(store.load()["notes"] == [], "both damaged: empty start, no crash")

    # Old format (a bare list) still loads.
    path.write_text(json.dumps([{"id": "z"}]), encoding="utf-8")
    check(store.load()["notes"][0]["id"] == "z", "old list format still loads")

print(f"storage safety: {checks} checks passed")
