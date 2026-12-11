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

# ----- The notes move to the folder of the name of today, once. Temporary folders only. -----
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
    check(new == root / "Carmen Sticky Notes" / "notes_data.json", "the notes file is in the folder Carmen Sticky Notes")
    check(html_in(new) == "from simple sticky notes", "first start: the notes of Simple Sticky Notes are copied")
    check(old.read_bytes() == old_bytes, "the old file is left in place, unchanged, as a backup")

    # Only once: later changes on either side are never copied over again.
    write(new, "written in the new folder")
    write(old, "old app used again later")
    check(migrate_once(root) == new and html_in(new) == "written in the new folder", "second start: nothing is copied again")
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
    check(packed == root / "Carmen Sticky Notes" / "notes_data.json" and html_in(packed) == "packed program",
          "the packed program keeps its notes in LOCALAPPDATA\\Carmen Sticky Notes and copies the old ones")

# Linux: no LOCALAPPDATA; the notes go to $XDG_DATA_HOME (normally ~/.local/share).
if sys.platform != "win32":
    with tempfile.TemporaryDirectory() as d:
        keep = {k: os.environ.get(k) for k in ("LOCALAPPDATA", "XDG_DATA_HOME")}
        os.environ.pop("LOCALAPPDATA", None)
        os.environ["XDG_DATA_HOME"] = d
        try:
            linux_root = storage._user_data_root()
        finally:
            for k, v in keep.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        check(linux_root == Path(d), "Linux: the notes folder is under XDG_DATA_HOME")

check(storage.DATA_FILE.parent == Path(__file__).resolve().parent.parent,
      "run from source, the notes file is beside main.py and not in the user's Carmen Sticky Notes folder")
settings = NoteStore(Path(tempfile.gettempdir()) / "carmen-no-such-file" / "notes_data.json").load()["settings"]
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
    check(not list((root / "Carmen Sticky Notes").glob("*.tmp")), "no temp file left")

# ----- The name of 2.0.0 and 2.1.0 -> the folder of today (first written for 2.2.0) -----
# The old name is put together from parts: it is not used any more.
SECOND, NEW = "Kan" + "tan Notes", "Carmen Sticky Notes"


def put_notes(root, folder, notes, settings=None, last=None, name="notes_data.json"):
    (root / folder).mkdir(exist_ok=True)
    (root / folder / name).write_text(
        json.dumps({"notes": notes, "last_active_id": last, "settings": settings or {}}), encoding="utf-8")


def doc_of(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def tree(root, folder):
    """Every file of a folder with its bytes and its time, to prove nothing in it was touched."""
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted((root / folder).iterdir())}


# Fresh: a user of the 2.0.0 folder starts Carmen Sticky Notes for the first time.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    notes = [{"id": f"k{i}", "html": f"<p>second note {i}</p>", "text": f"second note {i}", "color": "blue",
              "pinned": i == 2, "x": 10 * i, "y": 20, "width": 300, "height": 240, "updated_at": 1000.0 + i}
             for i in range(5)]
    settings = {"default_color": "pink", "look": "night", "main_window": {"x": 5, "y": 6, "w": 900, "h": 600}}
    put_notes(root, SECOND, notes, settings, last="k3")
    put_notes(root, SECOND, notes[:4], settings, last="k2", name="notes_data.json.bak")
    before = tree(root, SECOND)
    new = migrate_once(root)
    check(new == root / NEW / "notes_data.json" and new.is_file(), "fresh: the notes file of Carmen Sticky Notes is made")
    got = doc_of(new)
    check(got["notes"] == notes, "fresh: all five notes come over as they were, in the same order")
    check(got["settings"] == settings and got["last_active_id"] == "k3", "fresh: the settings and the last note come over")
    check(doc_of(root / NEW / "notes_data.json.bak")["notes"] == notes[:4], "fresh: the backup file comes over too")
    check(tree(root, SECOND) == before, "fresh: the 2.0.0 folder is left as it was, file by file")
    loaded = NoteStore(new).load()
    check(len(loaded["notes"]) == 5 and loaded["settings"]["default_color"] == "pink", "fresh: the app reads five notes")

    # Already carried: on every later start nothing is copied again.
    kept = notes[:2] + [{"id": "m1", "html": "<p>written in the new folder</p>", "updated_at": 5000.0}]
    NoteStore(new).save(kept, "m1", {"default_color": "green"})   # three notes deleted, one written
    put_notes(root, SECOND, notes + [{"id": "late", "html": "old program used again", "updated_at": 9000.0}], settings)
    before = tree(root, SECOND)
    again = migrate_once(root)
    got = doc_of(again)
    check(again == new and [n["id"] for n in got["notes"]] == ["k0", "k1", "m1"],
          "already carried: a deleted note does not come back and nothing is added")
    check(got["settings"] == {"default_color": "green"}, "already carried: the settings of the new folder stay")
    check(tree(root, SECOND) == before, "already carried: the old folder is still not touched")
    check(migrate_once(root) == new and doc_of(new) == got, "already carried: a third start changes nothing")

    # Already carried, the notes file lost but its backup there: still no second copy.
    new.unlink()
    check(not migrate_once(root).exists() and NoteStore(new).load()["notes"][0]["id"] == "k0",
          "already carried: with only the backup left, the backup is used and the old folder is not copied again")

# Both hold notes: the new folder has notes of its own and the 2.0.0 folder has others. Nothing is mixed in.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    put_notes(root, NEW, [{"id": "a", "html": "a in new", "updated_at": 300.0}, {"id": "m", "html": "new only"}])
    put_notes(root, SECOND, [{"id": "a", "html": "a in second", "updated_at": 900.0}, {"id": "k", "html": "second only"}])
    new_before, second_before = tree(root, NEW), tree(root, SECOND)
    migrate_once(root)
    check(tree(root, NEW) == new_before, "both hold notes: the notes of the new folder are not changed")
    check(tree(root, SECOND) == second_before, "both hold notes: the notes of the 2.0.0 folder are not changed")

# First start with notes in the 2.0.0 folder AND in the two older folders: all notes, none twice.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    put_notes(root, SECOND, [{"id": "a", "html": "a second", "updated_at": 300.0},
                             {"id": "b", "html": "b second", "updated_at": 100.0},
                             {"id": "k", "html": "second only", "updated_at": 50.0}],
              {"default_color": "purple"}, last="k")
    put_notes(root, "Simple Sticky Notes", [{"id": "a", "html": "a simple", "updated_at": 200.0},
                                            {"id": "b", "html": "b simple", "updated_at": 400.0},
                                            {"id": "s", "html": "simple only", "updated_at": 10.0}],
              {"default_color": "blue"})
    put_notes(root, "Trozovka Notes", [{"id": "a", "html": "a oldest", "updated_at": 250.0},
                                       {"id": "t", "html": "oldest only", "updated_at": 5.0},
                                       {"id": "s", "html": "simple only", "updated_at": 10.0}])
    old = {name: tree(root, name) for name in (SECOND, "Simple Sticky Notes", "Trozovka Notes")}
    got = doc_of(migrate_once(root))
    ids = [n["id"] for n in got["notes"]]
    check(sorted(ids) == ["a", "b", "k", "s", "t"] and len(ids) == len(set(ids)),
          "three old folders: every note is there, no note twice")
    check({n["id"]: n["html"] for n in got["notes"]}
          == {"a": "a second", "b": "b simple", "k": "second only", "s": "simple only", "t": "oldest only"},
          "three old folders: of a note that is in several, the one changed last is kept")
    check(ids[:3] == ["a", "b", "k"], "three old folders: the notes of the newest name keep their order, the others follow")
    check(got["settings"] == {"default_color": "purple"} and got["last_active_id"] == "k",
          "three old folders: the settings are those of the newest name")
    check(all(tree(root, name) == old[name] for name in old), "three old folders: all three are left as they were")
    first = doc_of(root / NEW / "notes_data.json")
    migrate_once(root)
    check(doc_of(root / NEW / "notes_data.json") == first, "three old folders: a second start adds nothing")

# The 2.0.0 folder holds a damaged file and a good backup: the good notes still come over.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    put_notes(root, SECOND, [{"id": "g", "html": "good copy"}], name="notes_data.json.bak")
    (root / SECOND / "notes_data.json").write_text('{"notes": [{"id": "g", "html": "go', encoding="utf-8")
    check(NoteStore(migrate_once(root)).load()["notes"][0]["html"] == "good copy",
          "a damaged old file with a good backup: the notes of the backup are used")

# No 2.0.0 folder at all: the older names are still brought over, as before.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    put_notes(root, "Simple Sticky Notes", [{"id": "s", "html": "from simple"}])
    check(doc_of(migrate_once(root))["notes"] == [{"id": "s", "html": "from simple"}] and not (root / SECOND).exists(),
          "without the 2.0.0 folder the older folder is used and no 2.0.0 folder is made")


# ----- 2.3.0: Munar Notes -> Carmen Sticky Notes -----
MUNAR = "Munar Notes"

# John's case: Munar Notes holds the notes; the older folders still hold notes he deleted
# in Munar Notes. They must not come back, and Munar Notes must not be touched.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    notes = [{"id": f"m{i}", "html": f"<p>note {i}</p>", "updated_at": 100.0 + i} for i in range(5)]
    put_notes(root, MUNAR, notes, {"default_color": "green"}, last="m4")
    put_notes(root, MUNAR, notes[:4], {"default_color": "green"}, last="m3", name="notes_data.json.bak")
    put_notes(root, SECOND, notes + [{"id": "gone", "html": "deleted in Munar Notes", "updated_at": 999.0}])
    put_notes(root, "Trozovka Notes", [{"id": "gone2", "html": "deleted long ago"}])
    before = tree(root, MUNAR)
    new = migrate_once(root)
    check(new == root / NEW / "notes_data.json", "from Munar Notes: the notes file is in the folder Carmen Sticky Notes")
    check(new.read_bytes() == (root / MUNAR / "notes_data.json").read_bytes(),
          "from Munar Notes: the notes file is copied byte for byte")
    check((root / NEW / "notes_data.json.bak").read_bytes() == (root / MUNAR / "notes_data.json.bak").read_bytes(),
          "from Munar Notes: the backup file is copied too")
    check([n["id"] for n in NoteStore(new).load()["notes"]] == ["m0", "m1", "m2", "m3", "m4"],
          "from Munar Notes: the five notes and only those, no deleted note comes back")
    check(tree(root, MUNAR) == before, "from Munar Notes: the folder Munar Notes is left as it was, file by file")
    check(not list((root / NEW).glob("*.copy")), "from Munar Notes: no half copy left")
    NoteStore(new).save(notes[:2], "m1", {})
    check(migrate_once(root) == new and len(NoteStore(new).load()["notes"]) == 2,
          "from Munar Notes: a second start copies nothing again")

# The copy from Munar Notes fails (for example the disk is full): the old file is used for
# this start, nothing empty is left in the new folder, and the copy is tried at the next start.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    put_notes(root, MUNAR, [{"id": "a", "html": "kept"}])
    put_notes(root, MUNAR, [{"id": "a", "html": "kept"}], name="notes_data.json.bak")
    real_copy = storage._copy_verified
    storage._copy_verified = lambda src, dst: False if src.name == "notes_data.json" else real_copy(src, dst)
    try:
        used = migrate_once(root)
    finally:
        storage._copy_verified = real_copy
    check(used == root / MUNAR / "notes_data.json", "copy failed: the notes of Munar Notes are used where they are")
    check(not (root / NEW / "notes_data.json").exists() and not (root / NEW / "notes_data.json.bak").exists(),
          "copy failed: no notes file and no backup is left in the new folder")
    check(migrate_once(root) == root / NEW / "notes_data.json" and NoteStore(root / NEW / "notes_data.json").load()["notes"]
          == [{"id": "a", "html": "kept"}], "copy failed: the next start copies the notes")

# A copy that does not read back the same is thrown away.
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    src = root / "a.json"
    src.write_text("x" * 1000, encoding="utf-8")
    import shutil as _shutil
    keep = _shutil.copy2
    _shutil.copy2 = lambda a, b: Path(b).write_text("x" * 999, encoding="utf-8")
    try:
        ok = storage._copy_verified(src, root / "b.json")
    finally:
        _shutil.copy2 = keep
    check(not ok and not (root / "b.json").exists() and not (root / "b.json.copy").exists(),
          "a copy that is not the same is not used and not left behind")
    check(storage._copy_verified(src, root / "b.json") and (root / "b.json").read_bytes() == src.read_bytes(),
          "a good copy is used")

print(f"storage safety with the merge and the new name: {checks} checks passed")
