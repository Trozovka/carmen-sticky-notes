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

# ----- 2.0.0: the notes move to "Kantan Notes", once. Temporary folders only. -----
import os  # noqa: E402

from stickynotes import storage  # noqa: E402
from stickynotes.storage import migrate_once  # noqa: E402


def write(path, html):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"notes": [{"id": "n", "html": html}], "last_active_id": "n", "settings": {}}),
                    encoding="utf-8")


def html_in(path):
    return NoteStore(path).load()["notes"][0]["html"]


with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    old = root / "Simple Sticky Notes" / "notes_data.json"
    write(old, "from simple sticky notes")
    old_bytes = old.read_bytes()
    new = migrate_once(root)
    check(new == root / "Kantan Notes" / "notes_data.json", "the notes file is in the folder Kantan Notes")
    check(html_in(new) == "from simple sticky notes", "first start: the notes of Simple Sticky Notes are copied")
    check(old.read_bytes() == old_bytes, "the old file is left in place, unchanged, as a backup")

    # Only once: later changes on either side are never copied over again.
    write(new, "written in kantan notes")
    write(old, "old app used again later")
    check(migrate_once(root) == new and html_in(new) == "written in kantan notes", "second start: nothing is copied again")
    check(html_in(old) == "old app used again later", "the old file is still not touched")

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    write(root / "Trozovka Notes" / "notes_data.json", "from trozovka notes")
    check(html_in(migrate_once(root)) == "from trozovka notes", "the older name Trozovka Notes is still brought over")

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    write(root / "Trozovka Notes" / "notes_data.json", "oldest")
    write(root / "Simple Sticky Notes" / "notes_data.json", "newer")
    check(html_in(migrate_once(root)) == "newer", "with both old folders the newer name wins")

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    # The old main file is missing but its backup is there: the backup comes over and is used.
    bak = root / "Simple Sticky Notes" / "notes_data.json.bak"
    write(bak, "only the backup was left")
    check(html_in(migrate_once(root)) == "only the backup was left", "an old backup alone is brought over too")

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    new = migrate_once(root)
    check(new.parent.is_dir() and not new.exists(), "no old notes: the folder is made and nothing is copied")
    check(NoteStore(new).load()["notes"] == [], "no old notes: empty start")

    # The packed program asks Windows for %LOCALAPPDATA%. Point that at the temporary folder.
    write(root / "Simple Sticky Notes" / "notes_data.json", "packed program")
    keep_env, keep_frozen = os.environ.get("LOCALAPPDATA"), getattr(sys, "frozen", None)
    os.environ["LOCALAPPDATA"], sys.frozen = str(root), True
    try:
        packed = storage._default_data_path()
    finally:
        if keep_env is None:
            del os.environ["LOCALAPPDATA"]
        else:
            os.environ["LOCALAPPDATA"] = keep_env
        if keep_frozen is None:
            del sys.frozen
        else:
            sys.frozen = keep_frozen
    check(packed == root / "Kantan Notes" / "notes_data.json" and html_in(packed) == "packed program",
          "the packed program keeps its notes in LOCALAPPDATA\\Kantan Notes and copies the old ones")

check(storage.DATA_FILE.parent == Path(__file__).resolve().parent.parent,
      "run from source, the notes file is beside main.py and not in the user's Kantan Notes folder")
settings = NoteStore(Path(tempfile.gettempdir()) / "kantan-no-such-file" / "notes_data.json").load()["settings"]
check(settings == {"default_color": "yellow"}, "new settings start with yellow notes and nothing about a look")
old_settings = Path(tempfile.mkdtemp()) / "notes_data.json"
old_settings.write_text(json.dumps({"notes": [], "last_active_id": None,
                                    "settings": {"look": "night", "list_on_top": False, "default_color": "blue"}}),
                        encoding="utf-8")
check(NoteStore(old_settings).load()["settings"] == {"look": "night", "list_on_top": False, "default_color": "blue"},
      "settings saved by 2.0.0 are read as they are, nothing is dropped")

print(f"storage safety: {checks} checks passed")

# Two old folders used at different times: every note comes over, the newest copy of each.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    def put(folder, notes):
        (root / folder).mkdir()
        (root / folder / "notes_data.json").write_text(
            json.dumps({"notes": notes, "last_active_id": None, "settings": {}}), encoding="utf-8")
    put("Simple Sticky Notes", [{"id": "a", "html": "a new", "updated_at": 200.0}, {"id": "b", "html": "b old", "updated_at": 100.0}])
    put("Trozovka Notes", [{"id": "a", "html": "a old", "updated_at": 100.0}, {"id": "b", "html": "b new", "updated_at": 300.0},
                           {"id": "c", "html": "only here", "updated_at": 50.0}, {"html": "no id"}, "not a note"])
    before = (root / "Trozovka Notes" / "notes_data.json").read_bytes()
    merged = {n["id"]: n["html"] for n in json.loads(migrate_once(root).read_text(encoding="utf-8"))["notes"]}
    check(merged == {"a": "a new", "b": "b new", "c": "only here"}, "two old folders: all notes, the newest copy of each")
    check((root / "Trozovka Notes" / "notes_data.json").read_bytes() == before, "the old file is only read")
    check(not list((root / "Kantan Notes").glob("*.tmp")), "no temp file left")

print(f"storage safety with the merge: {checks} checks passed")
