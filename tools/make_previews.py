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

from PySide6.QtGui import QFont, QFontDatabase  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from stickynotes import theme  # noqa: E402
from stickynotes.fonts import load_note_fonts  # noqa: E402
from stickynotes.note_manager import NoteManager  # noqa: E402
from stickynotes.panels import UpdatePanel  # noqa: E402
from stickynotes.storage import NoteStore  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
app = QApplication(sys.argv)
app.setStyle("Fusion")
# Without a screen Qt does not know the fonts of Windows. Load Segoe UI by hand,
# so the pictures show the same letters as the real windows.
for ttf in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "segoeuii.ttf"):
    font_file = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / ttf
    if font_file.is_file():
        QFontDatabase.addApplicationFont(str(font_file))
app.setFont(QFont(theme.FONT, theme.TEXT_PT))
load_note_fonts()

now = time.time()
samples = [
    ("yellow", "Pilot on board 0612", "Two tugs, starboard side alongside.", False, 0, True),
    ("charcoal", "Call agent for the garbage barge before noon.", "", False, 3600, False),
    ("blue", "ETA pilot station 1430 LT", "Draft fwd 9.20 m, aft 9.85 m.", True, 7200, False),
    ("green", "Fresh water 180 mt on arrival.", "", False, 90000, False),
    ("pink", "", "", False, 200000, False),
    ("purple", "Crew change list", "To the agent, with passport copies and seaman book copies.", False, 400000, False),
    ("gray", "Bunker survey Tuesday", "", False, 40000000, False),
]
notes = []
for i, (color, title, rest, pinned, age, sticky) in enumerate(samples):
    paragraphs = "".join(f"<p>{line}</p>" for line in (title, rest) if line)
    notes.append({"id": f"sample-{i}", "html": paragraphs, "color": color, "x": 40 + 30 * i, "y": 40 + 30 * i,
                  "width": 300, "height": 230, "font_size": 14, "font_v": 2, "always_on_top": i % 2 == 0,
                  "updated_at": now - age, "pinned": pinned, "sticky": False})
data_file = Path(tempfile.mkdtemp()) / "notes_data.json"
NoteStore(data_file).save(notes, "sample-0", {"default_color": "yellow"})
manager = NoteManager(app, data_path=data_file)
main = manager.load_all()
main.resize(1040, 680)


def shot(widget, name):
    app.processEvents()
    widget.grab().save(str(out / name))
    print("picture:", name)


shot(main, "main.png")
main.search.setText("pilot")
shot(main, "main-search.png")
main.search.setText("nothing like this")
shot(main, "main-search-nothing.png")
main.search.clear()
main.select("sample-1")
shot(main, "main-charcoal-note.png")
main.resize(700, 460)
shot(main, "main-small.png")
main.resize(1040, 680)
sticky = manager.pop_out("sample-0")
main.select("sample-0")
shot(main, "main-note-is-sticky.png")
shot(sticky, "sticky-pinned.png")
sticky.resize(100, 100)  # the smallest size the sticky note allows
shot(sticky, "sticky-smallest.png")
shot(sticky.color_menu(), "sticky-colour-menu.png")
dark = manager.pop_out("sample-1")
dark.pin_btn.click()
shot(dark, "sticky-not-pinned-charcoal.png")

menu = main._make_settings_menu()
menu.ensurePolished()
menu.adjustSize()
shot(menu, "settings-menu.png")
main.colour_menu.ensurePolished()
main.colour_menu.adjustSize()
shot(main.colour_menu, "settings-colour-of-new-notes.png")
shot(manager.show_how_to(), "how-to.png")
shot(manager.show_about(), "about.png")
suggest = manager.show_suggest()
suggest.text.setPlainText("A search box in the Notes List would help.")
shot(suggest, "suggest.png")
for status, result in (
    ("could-not", {"status": "error", "latest": None, "url": None}),
    ("ready", {"status": "update_available", "latest": "9.9.9", "url": "https://example.invalid/"}),
    ("newest", {"status": "up_to_date", "latest": "2.1.0", "url": "https://example.invalid/"}),
):
    box = UpdatePanel(fetch=lambda: {}, opener=lambda url: True)  # no internet in pictures
    box._show_result(result)
    box.adjustSize()
    shot(box, f"updates-{status}.png")

main.select("sample-3")
main.delete("sample-3")
shot(main, "main-note-deleted-undo.png")
manager.delete_note("sample-1")
shot(manager._undo_bar, "undo-bar.png")
manager._save_timer.stop()
manager.tray.hide()
print("done")
