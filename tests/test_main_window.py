"""The main window without a screen: list, search, order, pin, keys, Undo, sticky notes,
place and size. Run from the repo root on Windows:

    set QT_QPA_PLATFORM=offscreen
    python tests\\test_main_window.py

Every notes file is a temporary one; the user's own notes are never touched.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QRect, Qt  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase, QFontInfo  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit, QPushButton, QToolButton  # noqa: E402

from stickynotes import APP_NAME, icons, storage, theme  # noqa: E402
from stickynotes.chrome import fit_inside, main_screen  # noqa: E402
from stickynotes.fonts import load_note_fonts  # noqa: E402
from stickynotes.main_window import COMPACT_BELOW, DEFAULT_SIZE, MIN_SIZE, MainWindow  # noqa: E402
from stickynotes.note_manager import NoteManager  # noqa: E402
from stickynotes.palette import PALETTE  # noqa: E402
from stickynotes.storage import NoteStore  # noqa: E402

passed = 0


def check(what, ok):
    global passed
    if not ok:
        print("FAIL:", what)
        sys.exit(1)
    passed += 1
    print("ok  :", what)


app = QApplication(sys.argv)
app.setStyle("Fusion")
# Without a screen Qt does not know the fonts of Windows. Load Segoe UI by hand,
# so widths are measured with the same letters as in the real window.
for ttf in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "segoeuii.ttf"):
    font_file = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / ttf
    if font_file.is_file():
        QFontDatabase.addApplicationFont(str(font_file))
app.setFont(QFont(theme.FONT, theme.TEXT_PT))
load_note_fonts()

folder = Path(tempfile.mkdtemp())
tmp = folder / "notes_data.json"
check("the test never uses the user's own notes file", tmp != storage.DATA_FILE and "Carmen Sticky Notes" not in str(tmp))

# ----- notes as version 2.0.0 saved them -----
now = time.time()
OLD = [
    # id, colour, first line, second line, how long ago it was changed
    ("a", "yellow", "Pilot on board 0612", "Two tugs, starboard side alongside.", 500),
    ("b", "blue", "ETA pilot station 1430", "Draft fwd 9.20 m, aft 9.85 m.", 100),
    ("c", "green", "Fresh water 180 mt", "", 300),
    ("d", "charcoal", "Bunker survey Tuesday", "Ask the agent about the barge.", 200),
    ("e", "pink", "Crew change list", "Passport copies for the PILOT boat.", 400),
]
old_notes = []
for i, (nid, color, first, second, age) in enumerate(OLD):
    html = "".join(f'<p style="font-family:\'JetBrains Mono\'; font-size:14pt;">{line}</p>'
                   for line in (first, second) if line)
    old_notes.append({"id": nid, "html": html, "color": color, "x": 100 + 20 * i, "y": 90 + 10 * i, "width": 300,
                      "height": 240, "font_size": 14, "font_v": 2, "always_on_top": i % 2 == 0,
                      "updated_at": now - age})
tmp.write_text(json.dumps({"notes": old_notes, "last_active_id": "c",
                           "settings": {"default_color": "yellow", "look": "night", "list_on_top": False}}),
               encoding="utf-8")

manager = NoteManager(app, data_path=tmp)
main = manager.load_all()
manager.open_saved_stickies()
app.processEvents()


def titles():
    return [row["title"] for row in main.model.rows]


def ids():
    return [row["id"] for row in main.model.rows]


# ----- the window -----
check("the main window is made and shown", isinstance(main, MainWindow) and main.isVisible())
check("it is called Carmen Sticky Notes", main.windowTitle() == "Carmen Sticky Notes" == APP_NAME)
flags = main.windowFlags()
check("it is a normal window of Windows: frame, taskbar button, not kept on top",
      not (flags & Qt.FramelessWindowHint) and not (flags & Qt.WindowStaysOnTopHint)
      and (flags & Qt.WindowType_Mask) == Qt.Window)
check("it can be resized and has a smallest size", main.minimumSize() == MIN_SIZE and main.maximumWidth() > 5000)
check("no sticky note opens by itself for notes of 2.0.0", manager.notes == {})

# ----- the look -----
bar_image = main.top_bar.grab().toImage()
check("the top bar is teal #00695C", bar_image.pixelColor(4, 4).name().upper() == "#00695C" == theme.LOOK["teal"])
check("the top bar shows the Carmen logo with the program name in white",
      not main.brand.pixmap().isNull() and main.brand.accessibleName() == "Carmen Sticky Notes"
      and main.brand.parent() is main.top_bar and round(main.brand.pixmap().height() / main.brand.pixmap().devicePixelRatio())
      == theme.px(icons.HEADER_HEIGHT)
      and theme.LOOK["on_teal"] == "#FFFFFF" and "QLabel#brand { color: #FFFFFF" in main.styleSheet())
check("the gear is at the top right", main.settings_btn.parent() is main.top_bar
      and main.settings_btn.x() > main.brand.x() and main.settings_btn.toolTip() == "Settings"
      and main.top_bar.width() - main.settings_btn.geometry().right() < 20)
check("the surfaces are white and cream",
      "#mainWindow { background: #F7F5F0" in main.styleSheet() and "background: #FFFFFF" in main.styleSheet())
small = [w for kind in (QLabel, QToolButton, QPushButton, QLineEdit, QComboBox) for w in main.findChildren(kind)
         if (w.ensurePolished(), w.font().pointSizeF())[1] < 12]
check("no text in the main window is smaller than 12 pt", small == [])
check("the size the window opens with fits a 1366 x 768 laptop",
      DEFAULT_SIZE.width() <= 1366 - 16 and DEFAULT_SIZE.height() <= 768 - 40 - 48)

# ----- the list: order -----
check("the list shows every note, the one changed last first", ids() == ["b", "d", "c", "e", "a"])
check("the first line of a note is its title",
      titles() == ["ETA pilot station 1430", "Bunker survey Tuesday", "Fresh water 180 mt", "Crew change list",
                   "Pilot on board 0612"])
check("the rest of the note shows under the title", main.model.rows[0]["snippet"] == "Draft fwd 9.20 m, aft 9.85 m.")
check("the note used last is chosen and shown on the right",
      main.current_id() == "c" == main.editor.note_id and main.list.currentIndex().row() == 2
      and main.editor.body.toPlainText() == "Fresh water 180 mt" and main.stack.currentWidget() is main.editor)
check("the note is shown on its paper colour", PALETTE["green"]["body"] in main.editor.body.styleSheet())
check("the note is written in JetBrains Mono 14", "JetBrains Mono" in QFontInfo(main.editor.body.currentFont()).family()
      and round(main.editor.body.currentFont().pointSizeF()) == 14)

# ----- notes of 2.0.0 lose nothing -----
manager._save_all()
back = NoteStore(tmp).load()
kept = {n["id"]: n for n in back["notes"]}
check("every note of 2.0.0 is still there after the first save", sorted(kept) == ["a", "b", "c", "d", "e"])
check("colour, place, size, pin on top, letter size and 'last changed' are as they were",
      all(kept[o["id"]][k] == o[k] for o in old_notes
          for k in ("color", "x", "y", "width", "height", "font_size", "always_on_top", "updated_at")))
check("the words of every note are as they were",
      all(first in kept[nid]["html"] and second in kept[nid]["html"] for nid, _c, first, second, _a in OLD))
check("looking at a note does not move its 'last changed'", kept["c"]["updated_at"] == old_notes[2]["updated_at"])
check("settings of 2.0.0 stay in the file", back["settings"]["look"] == "night" and back["settings"]["list_on_top"] is False
      and back["settings"]["default_color"] == "yellow")
check("the save before is kept as a backup", tmp.with_name("notes_data.json.bak").is_file())

# ----- search -----
main.search.setText("pilot")
check("the search shows the notes with the word, in the title or in the text, as you type",
      ids() == ["b", "e", "a"])
check("capital and small letters are the same", (main.search.setText("PILOT"), ids())[1] == ["b", "e", "a"])
main.search.setText("pilot board")
check("with two words a note must have both", ids() == ["a"])
main.search.setText("pilot  1430")
check("the words can be anywhere in the note", ids() == ["b"])
check("the search does not change the note on the right", main.editor.note_id == "c" and main.current_id() == "c")
main.search.setText("no such word here")
check("nothing found says so", ids() == [] and not main.empty_label.isHidden()
      and main.empty_label.text() == "No note has these words.")
main.search.clear()
check("an empty search shows all notes again, in the same order",
      ids() == ["b", "d", "c", "e", "a"] and main.empty_label.isHidden() and main.list.currentIndex().row() == 2)
check("the search box says what it is for", main.search.placeholderText() == "Search" and "Ctrl+F" in main.search.toolTip())

# ----- typing: saved by itself, the list follows -----
before_stamp = manager.all_notes["c"]["updated_at"]
main.editor.body.setPlainText("Fresh water 200 mt\nReport to the chief.")
check("typing asks for a save", manager._editor_dirty and manager._save_timer.isActive())
manager._save_all()
saved = {n["id"]: n for n in NoteStore(tmp).load()["notes"]}
check("the new text is saved by itself", "Fresh water 200 mt" in saved["c"]["html"]
      and saved["c"]["text"] == "Fresh water 200 mt\nReport to the chief.")
check("new text moves 'last changed' and the note goes to the top of the list",
      saved["c"]["updated_at"] > before_stamp and ids()[0] == "c" and titles()[0] == "Fresh water 200 mt")
check("the note being written stays chosen", main.list.currentIndex().row() == 0 and main.editor.note_id == "c")
check("the window says Saved", main.editor.saved_label.text() == "Saved"
      and main.editor.changed_label.text().startswith("Changed "))
stamp = saved["c"]["updated_at"]
manager._save_all()
check("a save with no change leaves 'last changed' alone", manager.all_notes["c"]["updated_at"] == stamp)

# ----- choosing another note keeps the last letters of the one before -----
main.editor.body.setPlainText("Fresh water 210 mt")
main.select("d")
check("a click on another note shows it", main.editor.note_id == "d" and "Bunker survey" in main.editor.body.toPlainText())
check("the note before kept its last letters, with no wait for the save", manager.all_notes["c"]["text"] == "Fresh water 210 mt")
check("a charcoal note has light letters on dark paper",
      PALETTE["charcoal"]["body"] in main.editor.body.styleSheet() and PALETTE["charcoal"]["text"] in main.editor.body.styleSheet())

# ----- pin: at the top of the list -----
stamp_d = manager.all_notes["d"]["updated_at"]
check("the pin button says what it does", main.editor.pin_btn.text() == "Pin" and "top of the list" in main.editor.pin_btn.toolTip())
main.editor.pin_btn.click()
check("a pinned note goes to the top of the list", ids()[0] == "d" and main.model.rows[0]["pinned"]
      and main.editor.pin_btn.isChecked() and main.editor.pin_btn.text() == "Pinned")
check("the other notes follow, the one changed last first", ids() == ["d", "c", "b", "e", "a"])
check("pinning does not move 'last changed'", manager.all_notes["d"]["updated_at"] == stamp_d)
manager.set_pinned("a", True)
check("two pinned notes: the one changed last is first", ids() == ["d", "a", "c", "b", "e"])
manager._save_all()
check("the pin is saved", {n["id"]: n.get("pinned") for n in NoteStore(tmp).load()["notes"]}
      == {"a": True, "b": False, "c": False, "d": True, "e": False}
      or {n["id"]: bool(n.get("pinned")) for n in NoteStore(tmp).load()["notes"]}
      == {"a": True, "b": False, "c": False, "d": True, "e": False})
main.search.setText("pilot")
check("pinned notes are first in a search too", ids() == ["a", "b", "e"])
main.search.clear()
main.editor.pin_btn.click()
manager.set_pinned("a", False)
check("unpinned notes go back to their place by 'last changed'", ids() == ["c", "b", "d", "e", "a"]
      and not main.editor.pin_btn.isChecked())

# ----- keys -----
main.activateWindow()
main.list.setFocus()
app.processEvents()
main.select("c")
QTest.keyClick(main, Qt.Key_Tab, Qt.ControlModifier)
check("Ctrl+Tab goes to the next note", main.current_id() == "b" == main.editor.note_id)
QTest.keyClick(main, Qt.Key_Tab, Qt.ControlModifier)
QTest.keyClick(main, Qt.Key_Tab, Qt.ControlModifier)
QTest.keyClick(main, Qt.Key_Tab, Qt.ControlModifier)
check("Ctrl+Tab goes down the list", main.current_id() == "a")
QTest.keyClick(main, Qt.Key_Tab, Qt.ControlModifier)
check("after the last note Ctrl+Tab starts again at the top", main.current_id() == "c")
QTest.keyClick(main, Qt.Key_Backtab, Qt.ControlModifier | Qt.ShiftModifier)
check("Ctrl+Shift+Tab goes the other way", main.current_id() == "a")
main.editor.body.setFocus()
QTest.keyClick(main.editor.body, Qt.Key_Tab, Qt.ControlModifier)
check("Ctrl+Tab also works while writing in the note", main.current_id() == "c")

QTest.keyClick(main, Qt.Key_F, Qt.ControlModifier)
check("Ctrl+F puts the cursor in the search box", QApplication.focusWidget() is main.search)
QTest.keyClicks(main.search, "bunker")
check("typing in the search box filters at once", ids() == ["d"])
QTest.keyClick(main.search, Qt.Key_Return)
check("Enter opens the first note found, ready to write", main.current_id() == "d"
      and QApplication.focusWidget() is main.editor.body)
QTest.keyClick(main.editor.body, Qt.Key_Escape)
check("Esc clears the search", main.search.text() == "" and len(ids()) == 5)

count = len(manager.all_notes)
QTest.keyClick(main, Qt.Key_N, Qt.ControlModifier)
new_id = main.current_id()
check("Ctrl+N makes a new note, chosen and ready to write",
      len(manager.all_notes) == count + 1 and new_id not in ("a", "b", "c", "d", "e")
      and main.editor.note_id == new_id and QApplication.focusWidget() is main.editor.body
      and ids()[0] == new_id and titles()[0] == "(empty note)")
QTest.keyClicks(main.editor.body, "Call the agent")
manager.flush()
check("what is typed goes into the new note, in the note font",
      manager.all_notes[new_id]["text"] == "Call the agent" and "JetBrains Mono" in manager.all_notes[new_id]["html"]
      and manager.all_notes[new_id]["color"] == "yellow")
QTest.keyClick(main.editor.body, Qt.Key_B, Qt.ControlModifier)
check("Ctrl+B switches bold on", main.editor.bold_btn.isChecked())
QTest.keyClick(main.editor.body, Qt.Key_B, Qt.ControlModifier)
QTest.keyClick(main.editor.body, Qt.Key_I, Qt.ControlModifier)
check("Ctrl+I switches italic on", main.editor.italic_btn.isChecked() and not main.editor.bold_btn.isChecked())
QTest.keyClick(main.editor.body, Qt.Key_I, Qt.ControlModifier)
QTest.keyClick(main, Qt.Key_P, Qt.ControlModifier)
check("Ctrl+P pins the note", manager.current_notes()[new_id]["pinned"] is True)
QTest.keyClick(main, Qt.Key_P, Qt.ControlModifier)
check("Ctrl+P again unpins it", manager.current_notes()[new_id]["pinned"] is False)

# ----- Delete with Undo -----
manager._save_all()
main.select(new_id)
main.list.setFocus()
before = dict(manager.all_notes[new_id])
order_before = list(manager.all_notes)
rows_before = ids()
QTest.keyClick(main.list, Qt.Key_Delete)
manager._save_all()
check("Delete in the list deletes the chosen note at once, with no question",
      new_id not in manager.all_notes and new_id not in ids()
      and new_id not in [n["id"] for n in NoteStore(tmp).load()["notes"]])
check('"Note deleted." with Undo shows in the window', not main.undo_strip.isHidden()
      and main.undo_label.text() == "Note deleted." and main.undo_btn.text() == "Undo")
check("the note under it is chosen next", main.current_id() == rows_before[1] == main.editor.note_id)
check("the floating Undo bar is not used while the main window is in view",
      manager._undo_bar is None or not manager._undo_bar.isVisible())
QTest.keyClick(main.list, Qt.Key_Z, Qt.ControlModifier)
manager._save_all()
check("Ctrl+Z in the list brings the note back", new_id in manager.all_notes and ids() == rows_before)
check("the note is back exactly as it was",
      all(manager.all_notes[new_id][k] == before[k] for k in ("text", "color", "updated_at", "pinned", "font_size"))
      and "Call the agent" in manager.all_notes[new_id]["html"])
check("it is back in the same place in the store and is chosen again",
      list(manager.all_notes) == order_before and main.current_id() == new_id and main.editor.note_id == new_id)
check("it is back in the saved file", new_id in [n["id"] for n in NoteStore(tmp).load()["notes"]])
check("the Undo line goes away after Undo", main.undo_strip.isHidden())

main.editor.delete_btn.click()
check("the Delete button of the note does the same", new_id not in manager.all_notes and not main.undo_strip.isHidden())
main.undo_btn.click()
check("the Undo button brings it back", new_id in manager.all_notes and main.current_id() == new_id)

main.delete("e")
main.delete("a")
check("two notes deleted one after the other", "e" not in manager.all_notes and "a" not in manager.all_notes)
manager.undo_delete()
manager.undo_delete()
check("Undo twice brings both back", "e" in manager.all_notes and "a" in manager.all_notes and main.undo_strip.isHidden())
main.delete(new_id)
manager._undo_timer.timeout.emit()  # the 8 seconds are over
check("after 8 seconds the Undo line is gone and the note stays deleted",
      manager._undo_timer.interval() == 8000 and main.undo_strip.isHidden() and manager.undo_delete() is None
      and new_id not in manager.all_notes)

# typing right before a delete is not lost when Undo brings the note back
main.select("e")
main.editor.body.setPlainText("Crew change list, final")
main.delete("e")
manager.undo_delete()
check("letters typed just before Delete come back with Undo", manager.all_notes["e"]["text"] == "Crew change list, final"
      and main.editor.body.toPlainText() == "Crew change list, final")

# ----- sticky note: out of the main window and back -----
main.select("b")
main.editor.body.setPlainText("ETA pilot station 1445")
check("the sticky note button says what it does", main.editor.sticky_btn.text() == "Sticky note"
      and "small window of its own" in main.editor.sticky_btn.toolTip())
main.editor.sticky_btn.click()
app.processEvents()
sticky = manager.notes.get("b")
check("Sticky note opens the note in a small window of its own", sticky is not None and sticky.isVisible()
      and bool(sticky.windowFlags() & Qt.FramelessWindowHint))
check("the sticky note has the latest text, its colour and its place of 2.0.0",
      sticky.body.toPlainText() == "ETA pilot station 1445" and PALETTE["blue"]["body"] in sticky.frame.styleSheet()
      and (sticky.width(), sticky.height()) == (300, 240))
check("a note that was not pinned on top in 2.0.0 is not on top now", not (sticky.windowFlags() & Qt.WindowStaysOnTopHint))
check("the main window says where the note is",
      main.stack.currentWidget() is main.message and main.message.label.text() == "This note is open as a sticky note."
      and main.message.first_btn.text() == "Show it" and main.message.second_btn.text() == "Bring it back here"
      and main.editor.note_id is None)
check("the list marks the sticky note", main.model.rows[main.model.row_of("b")]["sticky"] is True)
sticky.body.setPlainText("ETA pilot station 1500")
manager._save_all()
check("the list follows what is typed in the sticky note", main.model.rows[main.model.row_of("b")]["title"] == "ETA pilot station 1500")
check("the file knows it is a sticky note", {n["id"]: n.get("sticky") for n in NoteStore(tmp).load()["notes"]}["b"] is True)
main.select("d")
main.select("b")
check("choosing a sticky note in the list never opens a second copy of it",
      main.stack.currentWidget() is main.message and len(manager.notes) == 1)

# a new start opens the sticky note again
again = NoteManager(app, data_path=tmp, tray=False)
again_main = again.load_all(show=False)
check("after a new start the main window does not take over a sticky note",
      again.is_sticky("b") and again_main.editor.note_id != "b")
again.open_saved_stickies()
check("after a new start the sticky note is open again, with its text",
      "b" in again.notes and again.notes["b"].body.toPlainText() == "ETA pilot station 1500")
again._quitting = True
again.notes["b"].close()
again._save_timer.stop()
again_main.close()

sticky.close_btn.click()
app.processEvents()
check("the cross closes the sticky note and the note is kept", "b" not in manager.notes and "b" in manager.all_notes
      and manager.all_notes["b"]["sticky"] is False)
check("the note is back in the main window", main.stack.currentWidget() is main.editor and main.editor.note_id == "b"
      and main.editor.body.toPlainText() == "ETA pilot station 1500"
      and main.model.rows[main.model.row_of("b")]["sticky"] is False)

main.select("c")
main.activateWindow()
main.list.setFocus()
app.processEvents()
QTest.keyClick(main, Qt.Key_O, Qt.ControlModifier)
app.processEvents()
check("Ctrl+O opens the chosen note as a sticky note", "c" in manager.notes)
main.message.second_btn.click()
app.processEvents()
check('"Bring it back here" closes the sticky note and shows the note in the window',
      "c" not in manager.notes and main.editor.note_id == "c" and main.stack.currentWidget() is main.editor)

# a note made in the main window has no place yet: the sticky note opens in view
fresh = manager.create_note()
main.refresh()
window = manager.pop_out(fresh)
check("a note that never was a sticky note opens on the screen", main_screen().contains(window.pos()))
bin_id = window.note_id
window.delete_btn.click()
app.processEvents()
check("the bin of a sticky note deletes it and shows the floating Undo bar where it was",
      bin_id not in manager.all_notes and manager._undo_bar is not None and manager._undo_bar.isVisible())
manager._undo_bar.undo_btn.click()
app.processEvents()
check("Undo brings the sticky note back as a sticky note", bin_id in manager.notes and manager.notes[bin_id].isVisible())
manager.notes[bin_id].close()
manager.delete_note(bin_id)
manager._forget_deleted()

# the plus on a sticky note and "All notes"
one = manager.pop_out("a")
one.new_btn.click()
app.processEvents()
check("the plus on a sticky note makes a new sticky note", len(manager.notes) == 2)
extra = [n for n in manager.notes.values() if n is not one][0]
check("the new sticky note is in the list of the main window", extra.note_id in ids())
main.hide()
one.notes_list_btn.click()
app.processEvents()
check('"All notes" on a sticky note shows the main window with that note chosen',
      main.isVisible() and main.current_id() == "a" and one.notes_list_btn.toolTip() == "All notes")
manager.delete_note(extra.note_id)
manager._forget_deleted()
one.close()
app.processEvents()

# ----- an old note (Calibri 12, before 1.5.0) is moved to the note font once -----
manager.all_notes["old"] = {"id": "old", "html": "<p style='font-family:Calibri; font-size:12pt'>old note</p>",
                            "font_size": 12, "updated_at": 5000.0}
main.refresh()
main.select("old")
check("an old note is moved to JetBrains Mono 14 when it is shown",
      "JetBrains Mono" in manager.all_notes["old"]["html"] and manager.all_notes["old"]["font_size"] == 14
      and manager.all_notes["old"]["font_v"] == 2)
check("that does not count as a change by the user", manager.all_notes["old"]["updated_at"] == 5000.0)
check("a note without its plain text gets it from the saved words", main.model.rows[main.model.row_of("old")]["title"] == "old note")
main.delete("old")
manager._forget_deleted()

# ----- the settings menu -----
menu = main._make_settings_menu()
check("the settings menu: How to use, Colour of new notes, Check for updates, Suggest an improvement, About",
      [a.text() for a in menu.actions()]
      == ["How to use", "Colour of new notes", "Check for updates", "Suggest an improvement", "About"])
check("there is no Day / Night in the menu", not any("Night" in a.text() or "Day" in a.text() for a in menu.actions()))
check("the colour of new notes offers the seven colours and marks the one in use",
      [a.text() for a in main.colour_menu.actions()]
      == ["Yellow  (chosen)", "Green", "Pink", "Purple", "Blue", "Grey", "Charcoal"])
main.colour_actions["green"].trigger()
main.new_note()
green_id = main.current_id()
check("a new note takes the chosen colour", manager.all_notes[green_id]["color"] == "green"
      and PALETTE["green"]["body"] in main.editor.body.styleSheet() and main.colour_actions["green"].isChecked())
manager._save_all()
check("the colour of new notes is saved", NoteStore(tmp).load()["settings"]["default_color"] == "green")
colour_menu = main.editor.color_menu()
colour_menu.actions()[4].trigger()
manager.flush()
check("the colour button changes the paper of the note and its strip in the list",
      manager.all_notes[green_id]["color"] == "blue" and main.model.rows[main.model.row_of(green_id)]["color"] == "blue"
      and main.editor.color_btn.toolTip() == "Colour of this note")
main.delete(green_id)
manager._forget_deleted()
manager.set_setting("default_color", "yellow")
how = manager.show_how_to()
check("F1 and the menu open How to use", how.isVisible() and how.windowTitle() == "How to use")
how.close()

# ----- place and size are remembered -----
main.showNormal()
main.resize(700, 500)
main.move(40, 30)
main.splitter.setSizes([300, 400])
app.processEvents()
main._state_changed()
main._keep_state()
manager._save_all()
state = NoteStore(tmp).load()["settings"]["main_window"]
check("size, place and the width of the list are saved",
      (state["width"], state["height"], state["x"], state["y"]) == (700, 500, 40, 30)
      and state["maximized"] is False and abs(state["list_width"] - 300) <= 2)

second = NoteManager(app, data_path=tmp, tray=False)
second_main = second.load_all()
app.processEvents()
check("a new start opens the window with the same size and place",
      (second_main.width(), second_main.height(), second_main.x(), second_main.y()) == (700, 500, 40, 30))
check("and the same width of the list", abs(second_main.splitter.sizes()[0] - 300) <= 2)
check("and the note used last", second_main.current_id() == manager.last_active_id)
second_main.showMaximized()
app.processEvents()
second_main._keep_state()
kept_state = second.settings["main_window"]
check("a maximised window is remembered as maximised, with its size from before",
      kept_state["maximized"] is True and (kept_state["width"], kept_state["height"]) == (700, 500))
second._save_timer.stop()
second_main.hide()

third = NoteManager(app, data_path=tmp, tray=False)
third.settings = {"main_window": {"x": -9000, "y": -9000, "width": 99999, "height": 99999, "maximized": False,
                                  "list_width": 5}}
third_main = third._main_window()
area = main_screen()
check("a place on a screen that is gone comes back to the main screen", area.contains(third_main.pos()))
check("a size too big for the screen is cut to the screen",
      third_main.width() <= area.width() and third_main.height() <= area.height())
third_main.show()
app.processEvents()
check("the list is never narrower than 260", third_main.splitter.sizes()[0] >= 260)
third_main.hide()
fourth = NoteManager(app, data_path=tmp, tray=False)
fourth.settings = {"main_window": "not a dict"}
fourth_main = fourth._main_window()
check("odd saved values do not stop the window", fourth_main.width() >= MIN_SIZE.width() and area.contains(fourth_main.pos()))
# ----- the window stays inside the free part of the screen -----
sixth = NoteManager(app, data_path=tmp, tray=False)
sixth.settings = {"main_window": {"x": area.left() + 40, "y": area.bottom() - 120, "width": 700, "height": 500,
                                  "maximized": False}}
sixth_main = sixth._main_window()
check("a place with the lower edge under the taskbar keeps its top strip on the screen (as before)",
      sixth_main.geometry().bottom() > area.bottom())
sixth_main.show_front()
app.processEvents()
check("at the start the whole window is moved up into the free part of the screen",
      area.contains(sixth_main.frameGeometry()) and sixth_main.height() == 500)
sixth_main.move(area.right() - 200, area.bottom() - 50)
app.processEvents()
sixth_main._screens_changed()
sixth._save_timer.stop()
sixth_main._screen_timer.timeout.emit()
app.processEvents()
check("after a screen change the window is put back inside the free part of the screen",
      area.contains(sixth_main.frameGeometry()))
check("a window bigger than the free part is made smaller to fit",
      fit_inside(QRect(-50, -50, area.width() + 300, area.height() + 300), area) == area)
sixth_main._screen_timer.stop()
sixth_main.hide()
fifth = NoteManager(app, data_path=tmp, tray=False)
fifth.settings = {"main_window": {"x": 10, "y": 10, "width": 700, "height": 500, "maximized": True}}
fifth_main = fifth._main_window()
fifth_main.show_front()
app.processEvents()
check("a window saved maximised opens maximised", fifth_main.isMaximized())
fifth_main.hide()

# ----- the smallest size keeps every button in view -----
main.resize(MIN_SIZE)
app.processEvents()
tools = main.editor.tools
check("at the smallest size the buttons of the note show as icons and all fit",
      main.editor.pin_btn.toolButtonStyle() == Qt.ToolButtonIconOnly
      and all(tools.rect().contains(b.geometry()) for b in (main.editor.bold_btn, main.editor.italic_btn,
              main.editor.size_combo, main.editor.color_btn, main.editor.pin_btn, main.editor.sticky_btn,
              main.editor.delete_btn)))
check("icon buttons still say what they do", all(b.toolTip() for b in (main.editor.pin_btn, main.editor.sticky_btn, main.editor.delete_btn)))
check("search and New note fit beside each other", main.search.width() >= 90 and main.new_btn.text() == "New note"
      and main.new_btn.geometry().right() <= main.list_pane.width())
main.resize(784, 600)
main.splitter.setSizes([260, 524])
app.processEvents()
check("the screen of the test is wide enough to try the words on the buttons", main.editor.width() < COMPACT_BELOW)
main.editor.resize(COMPACT_BELOW + 10, main.editor.height())
app.processEvents()
check("with room for them the buttons show their words, and they still fit",
      main.editor.pin_btn.toolButtonStyle() == Qt.ToolButtonTextBesideIcon
      and main.editor.delete_btn.text() == "Delete" and main.editor.sticky_btn.text() == "Sticky note"
      and main.editor.tools.rect().contains(main.editor.delete_btn.geometry())
      and main.editor.color_btn.geometry().right() < main.editor.pin_btn.geometry().left())
main.resize(783, 600)
app.processEvents()

# ----- closing the window does not stop the program; a second start shows it again -----
main.activateWindow()
main.list.setFocus()
app.processEvents()
QTest.keyClick(main, Qt.Key_W, Qt.ControlModifier)
app.processEvents()
check("Ctrl+W closes the window", not main.isVisible())
check("the notes are still there and nothing is deleted", len(manager.all_notes) >= 5)
manager.show_from_second_start()
app.processEvents()
check("a second start of the program shows the window again", main.isVisible())
main.showMinimized()
manager.show_from_second_start()
app.processEvents()
check("also when it was minimised", main.isVisible() and not main.isMinimized())

# ----- the very first start: one empty note, ready -----
first = NoteManager(app, data_path=folder / "first" / "notes_data.json", tray=False)
(folder / "first").mkdir()
first_main = first.load_all()
check("with no notes yet the window opens with one empty note to write in",
      len(first.all_notes) == 1 and first_main.editor.note_id == first_main.current_id() is not None
      and first_main.stack.currentWidget() is first_main.editor)
only = first_main.current_id()
first_main.delete(only)
check("with every note deleted the window says so and offers a new note",
      first_main.stack.currentWidget() is first_main.message and first_main.message.label.text() == "No notes yet."
      and first_main.message.first_btn.text() == "New note" and first_main.message.second_btn.isHidden()
      and first_main.empty_label.text() == "No notes yet.")
first_main.message.first_btn.click()
check("the button makes one", len(first.all_notes) == 1 and first_main.stack.currentWidget() is first_main.editor)
first._save_timer.stop()
first_main.hide()

# ----- a save that fails is said and tried again -----
real_save = manager.store.save


def no_room(*args):
    raise OSError("disk full")


main.select("e")
main.editor.body.setPlainText("Crew change list, disk was full")
manager.store.save = no_room
manager._save_timer.stop()
check("a save that fails does not stop the program", manager._save_all() is False)
check("the window says the note is not saved yet", main.editor.saved_label.text() == "Not saved yet. Trying again.")
check("the note is still in the program and a new try is set", manager.all_notes["e"]["text"] == "Crew change list, disk was full"
      and manager._retry_timer.isActive() and manager._retry_timer.interval() == 5000)
manager.store.save = real_save
manager._retry_timer.timeout.emit()
manager._retry_timer.stop()
check("the next try saves it", main.editor.saved_label.text() == "Saved"
      and {n["id"]: n for n in NoteStore(tmp).load()["notes"]}["e"]["text"] == "Crew change list, disk was full")

# ----- quitting keeps everything, and sticky notes stay sticky notes -----
manager.pop_out("d")
main.select("e")
main.editor.body.setPlainText("Crew change list, typed right before Quit")
manager.shutdown()
final = {n["id"]: n for n in NoteStore(tmp).load()["notes"]}
check("letters typed right before Quit are saved", final["e"]["text"] == "Crew change list, typed right before Quit")
manager.notes["d"].close()
app.processEvents()
check("a sticky note open at Quit is a sticky note at the next start", final["d"]["sticky"] is True
      and manager.all_notes["d"]["sticky"] is True)

for other in (again, second, third, fourth, fifth, first, manager):
    other._save_timer.stop()
    other._retry_timer.stop()
    other._undo_timer.stop()
    if other.tray is not None:
        other.tray.hide()
print(f"\nAll {passed} checks passed. Main window.")
