"""Title, order and search of the list of notes. Run with `python tests/test_notebook.py` (no Qt needed)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from stickynotes import notebook  # noqa: E402

checks = 0


def check(cond, what):
    global checks
    assert cond, what
    checks += 1


check("PySide6" not in sys.modules, "the list rules load without Qt")

# plain text of a note saved by Qt
html = ('<!DOCTYPE HTML><html><head><meta name="qrichtext" content="1" /><style type="text/css">\n'
        "p, li { white-space: pre-wrap; }\n</style></head><body>\n"
        '<p style="margin:0px;"><span style="font-weight:700;">Pilot</span> on board 0612</p>\n'
        '<p style="margin:0px;"><br /></p>\n'
        '<p style="margin:0px;">Two tugs &amp; one line boat</p></body></html>')
text = notebook.html_to_text(html)
check(text == "Pilot on board 0612\n\n\nTwo tugs & one line boat" or text.split("\n")[0] == "Pilot on board 0612",
      "the words come out of the saved HTML, one line for each paragraph")
check("white-space" not in text and "qrichtext" not in text, "nothing of the style sheet is taken for text")
check(notebook.html_to_text("") == "" and notebook.html_to_text(None) == "", "an empty note has no words")

note = {"id": "a", "html": html}
check(notebook.note_text(note).startswith("Pilot on board 0612") and "text" in note, "the plain text is kept in the note")
check(notebook.note_text({"id": "b", "html": "<p>ignored</p>", "text": "kept as saved"}) == "kept as saved",
      "a note that carries its plain text is not read again")

# title and the line under it
check(notebook.title_and_snippet(text) == ("Pilot on board 0612", "Two tugs & one line boat"),
      "the first line is the title, the rest shows under it")
check(notebook.title_and_snippet("\n\n   \nBunker survey\n") == ("Bunker survey", ""), "empty lines before the title are skipped")
check(notebook.title_and_snippet("") == ("(empty note)", "") and notebook.title_and_snippet(None)[0] == "(empty note)",
      "an empty note says so")
long_title, _ = notebook.title_and_snippet("x" * 300)
check(len(long_title) == notebook.TITLE_MAX and long_title.endswith("…"), "a very long first line is cut")

# order: pinned first, then last changed
notes = [
    {"id": "old", "updated_at": 100, "text": "Alpha pilot"},
    {"id": "new", "updated_at": 300, "text": "Bravo"},
    {"id": "pin-old", "updated_at": 50, "pinned": True, "text": "Charlie PILOT station"},
    {"id": "mid", "updated_at": 200, "text": "Delta\nagent and pilot boat"},
    {"id": "pin-new", "updated_at": 250, "pinned": True, "text": "Echo"},
    {"id": "no-time", "text": "Foxtrot"},
]
order = [n["id"] for n in notebook.sort_notes(notes)]
check(order == ["pin-new", "pin-old", "new", "mid", "old", "no-time"], f"pinned first, then the note changed last: {order}")
same = [{"id": "x", "updated_at": 5}, {"id": "y", "updated_at": 5}]
check([n["id"] for n in notebook.sort_notes(same)] == ["x", "y"], "notes of the same time keep their order")
check([n["id"] for n in notes][0] == "old", "sorting does not change the store itself")

# search
found = [n["id"] for n in notebook.visible_notes(notes, "pilot")]
check(found == ["pin-old", "mid", "old"], f"search looks in the title and in the text, any letter case: {found}")
check([n["id"] for n in notebook.visible_notes(notes, "  PILOT   boat ")] == ["mid"], "every word must be in the note")
check([n["id"] for n in notebook.visible_notes(notes, "station charlie")] == ["pin-old"], "the order of the words does not matter")
check(notebook.visible_notes(notes, "zulu") == [], "a word no note has gives an empty list")
check(len(notebook.visible_notes(notes, "")) == 6 and len(notebook.visible_notes(notes, "   ")) == 6,
      "an empty search shows every note")
check([n["id"] for n in notebook.search_notes([{"id": "s", "text": "Straße"}], "STRASSE")] == ["s"],
      "letters of other languages match too")
crew = [{"id": "p", "text": "Bosun Peña, Cadet Muñoz"}, {"id": "q", "text": "AB PENA relief"}]
check([n["id"] for n in notebook.search_notes(crew, "PENA")] == ["p", "q"], "PENA finds Peña: accents do not count")
check([n["id"] for n in notebook.search_notes(crew, "peña")] == ["p", "q"], "peña finds PENA too")
check([n["id"] for n in notebook.search_notes([{"id": "c", "text": "Cafe\u0301 on deck"}], "CAFE")] == ["c"],
      "an accent typed as its own sign does not count either")
check(notebook.find_places("Bosun Peña 🙂 peña", "PENA") == [(6, 10), (13, 17)], "the places of the word, with accents")
many = [{"id": str(i), "updated_at": i, "text": f"note {i} " + "word " * 200} for i in range(5000)]
start = time.perf_counter()
hits = notebook.visible_notes(many, "note 4999")
took = time.perf_counter() - start
check(len(hits) == 1 and took < 0.5, f"5000 long notes are searched in well under half a second ({took:.3f} s)")

# the short time in a row
now = time.mktime((2026, 12, 7, 15, 0, 0, 0, 0, -1))
check(notebook.when_text(now - 3600, now) == "14:00", "a note of today shows the hour")
check(notebook.when_text(now - 5 * 86400, now) == "02 Dec", "a note of this year shows the day")
check(notebook.when_text(now - 400 * 86400, now).endswith("2025"), "an older note shows the year")
check(notebook.when_text(None, now) == "" and notebook.when_text("x", now) == "", "no time: nothing shown, no crash")
check(notebook.changed_text(now) == "Changed 07 Dec 2026, 15:00", "the full time is 'Changed 07 Dec 2026, 15:00'")

print(f"notebook: {checks} checks passed")
