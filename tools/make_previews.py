"""Draws the windows of the app into PNG files without a screen, to look at them.

    python tools\\make_previews.py <folder for the pictures>

It uses a temporary notes file with made-up notes. The user's own notes are never read."""
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication  # noqa: E402

from stickynotes import theme  # noqa: E402
from stickynotes.fonts import load_note_fonts  # noqa: E402
from stickynotes.note_manager import NoteManager  # noqa: E402
from stickynotes.panels import UpdatePanel  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
app = QApplication(sys.argv)
load_note_fonts()
# Without a screen Qt does not know the fonts of Windows. Load Segoe UI by hand,
# so the pictures show the same letters as the real windows.
from PySide6.QtGui import QFontDatabase  # noqa: E402

for ttf in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "segoeuii.ttf"):
    font_file = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / ttf
    if font_file.is_file():
        QFontDatabase.addApplicationFont(str(font_file))
manager = NoteManager(app, data_path=Path(tempfile.mkdtemp()) / "notes_data.json")
manager.settings = {"look": "day", "default_color": "yellow", "list_on_top": True}
manager.apply_look()


def shot(widget, name):
    app.processEvents()
    widget.grab().save(str(out / name))
    print("picture:", name)


now = time.time()
samples = [
    ("yellow", "Pilot on board 0612. Two tugs, starboard side alongside.", True, 0),
    ("charcoal", "Call agent for the garbage barge before noon.", False, 3600),
    ("blue", "ETA pilot station 1430 LT. Draft fwd 9.20 m, aft 9.85 m.", True, 7200),
    ("green", "Fresh water 180 mt on arrival.", True, 90000),
    ("pink", "", True, 200000),
    ("purple", "Crew change list to the agent, with passport copies and seaman book copies.", False, 400000),
    ("gray", "Bunker survey Tuesday.", True, 900000),
]
notes = []
for i, (color, text, pinned, age) in enumerate(samples):
    note = manager._add_note(data={"color": color, "x": 20 + 30 * i, "y": 20 + 30 * i, "width": 300, "height": 230,
                                   "always_on_top": pinned, "updated_at": now - age})
    if text:
        note.body.setPlainText(text)
    notes.append(note)
manager.flush()
for note, (color, text, pinned, age) in zip(notes, samples):
    manager.all_notes[note.note_id]["updated_at"] = now - age  # made-up times for the picture

shot(notes[0], "note-pinned.png")
shot(notes[1], "note-not-pinned-charcoal.png")
shot(notes[5], "note-not-pinned.png")
notes[2].resize(100, 100)  # the smallest size the note allows
shot(notes[2], "note-smallest.png")
shot(notes[0].color_menu(), "note-colour-menu.png")

for look in ("day", "night"):
    manager._on_settings_changed({"look": look})
    panel = manager.show_notes_list()
    shot(panel, f"list-{look}.png")
    panel.settings_menu.ensurePolished()
    panel.settings_menu.adjustSize()
    shot(panel.settings_menu, f"settings-menu-{look}.png")
    shot(manager.show_how_to(), f"how-to-{look}.png")
    shot(manager.show_about(), f"about-{look}.png")
    suggest = manager.show_suggest()
    suggest.text.setPlainText("A search box in the Notes List would help.")
    shot(suggest, f"suggest-{look}.png")
    shot(manager.show_look(), f"day-night-{look}.png")
    for status, result in (
        ("could-not", {"status": "error", "latest": None, "url": None}),
        ("ready", {"status": "update_available", "latest": "2.1.0", "url": "https://example.invalid/"}),
        ("newest", {"status": "up_to_date", "latest": "2.0.0", "url": "https://example.invalid/"}),
    ):
        box = UpdatePanel(fetch=lambda: {}, opener=lambda url: True)  # no internet in pictures
        box.apply_theme(theme.tokens_for(look))
        box._show_result(result)
        box.adjustSize()
        shot(box, f"updates-{status}-{look}.png")
    panel.set_on_top(False)
    panel._show_pin_state()
    shot(panel, f"list-{look}-not-pinned.png")
    panel.set_on_top(True)
    panel._show_pin_state()

manager.delete_note(notes[6].note_id)
shot(manager._undo_bar, "undo-bar.png")
manager._save_timer.stop()
manager.tray.hide()
print("done")
