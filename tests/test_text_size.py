"""The Windows "Text size" setting, and the marks of the search. Run from the repo root on Windows:

    set QT_QPA_PLATFORM=offscreen
    python tests\\test_text_size.py

Temporary notes files only. The Windows setting itself is never changed; the test sets the factor by hand.
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from stickynotes import theme  # noqa: E402

passed = 0


def check(what, ok):
    global passed
    if not ok:
        print("FAIL:", what)
        sys.exit(1)
    passed += 1
    print("ok  :", what)


# ----- the factor, without Qt -----
check("the factor rules load without Qt", "PySide6" not in sys.modules)
check("100 to 225 percent give 1.0 to 2.25",
      [theme.scale_from(v) for v in (100, 134, 150, 225)] == [1.0, 1.34, 1.5, 2.25])
check("the value as Windows keeps it (a number) and as text both work", theme.scale_from("134") == 1.34 == theme.scale_from(0x86))
check("under 100, over 225 and odd values are put right",
      [theme.scale_from(v) for v in (0, 50, 99, 226, 1000, None, "", "big", -5)] == [1.0, 1.0, 1.0, 2.25, 2.25, 1.0, 1.0, 1.0, 1.0])
check("the Windows setting is used", theme.windows_text_scale({}, read=lambda: 134) == 1.34)
check("a setting that was never changed is 100 %", theme.windows_text_scale({}, read=lambda: 100) == 1.0)
check("the author's switch wins over the Windows setting",
      theme.windows_text_scale({theme.TEXT_SIZE_SWITCH: "100"}, read=lambda: 134) == 1.0
      and theme.windows_text_scale({theme.TEXT_SIZE_SWITCH: "175"}, read=lambda: 100) == 1.75)
check("an empty switch is no switch", theme.windows_text_scale({theme.TEXT_SIZE_SWITCH: ""}, read=lambda: 150) == 1.5)
check("at the start the factor is 1 and text is 12 pt", theme.SCALE == 1.0 and theme.TEXT_PT == 12 and theme.BAR_HEIGHT == 52)
theme.set_scale(1.34)
check("at 134 % text is 16 pt, the headings follow, lengths grow",
      (theme.TEXT_PT, theme.pt(13), theme.pt(14), theme.pt(16), theme.px(100), theme.BAR_HEIGHT) == (16, 17, 19, 21, 134, 70))
sheet = theme.window_qss("x") + theme.panel_qss() + theme.menu_qss()
check("the style sheets use the bigger sizes and no 12 pt is left", "font-size: 16pt" in sheet and "font-size: 19pt" in sheet
      and "12pt" not in sheet and "13pt" not in sheet)
theme.set_scale(9)
check("the factor never goes over 2.25 or under 1", theme.SCALE == 2.25 and theme.set_scale(0.2) == 1.0 and theme.TEXT_PT == 12)

# ----- windows at 134 % -----
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QFont, QFontDatabase  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit, QPushButton, QToolButton  # noqa: E402

from stickynotes.chrome import main_screen  # noqa: E402
from stickynotes.fonts import load_note_fonts  # noqa: E402
from stickynotes.main_window import DEFAULT_SIZE, MIN_SIZE  # noqa: E402
from stickynotes.note_manager import NoteManager  # noqa: E402
from stickynotes.storage import NoteStore  # noqa: E402

app = QApplication(sys.argv)
app.setStyle("Fusion")
for ttf in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf", "segoeuii.ttf"):
    font_file = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / ttf
    if font_file.is_file():
        QFontDatabase.addApplicationFont(str(font_file))
load_note_fonts()
area = main_screen()


def notes_file(settings):
    now = time.time()
    html = ("<p style=\"font-family:'JetBrains Mono'; font-size:14pt;\">Pilot on board 0612</p>"
            "<p style=\"font-family:'JetBrains Mono'; font-size:14pt;\">The pilot boat is alongside. Pilot ladder port side.</p>")
    notes = [
        {"id": "a", "html": html, "color": "yellow", "x": 60, "y": 50, "width": 300, "height": 240, "font_size": 14,
         "font_v": 2, "always_on_top": False, "updated_at": now - 10},
        {"id": "b", "html": html.replace("Pilot on board 0612", "Bunker survey"), "color": "blue", "x": 90, "y": 70,
         "width": 300, "height": 240, "font_size": 14, "font_v": 2, "always_on_top": False, "updated_at": now - 500},
    ]
    path = Path(tempfile.mkdtemp()) / "notes_data.json"
    path.write_text(json.dumps({"notes": notes, "last_active_id": "a", "settings": settings}), encoding="utf-8")
    return path


def start(scale, settings):
    theme.set_scale(scale)
    app.setFont(QFont(theme.FONT, theme.TEXT_PT))
    path = notes_file(settings)
    manager = NoteManager(app, data_path=path, tray=False)
    return manager, manager.load_all(), path


def stop(manager):
    manager._save_timer.stop()
    for note in list(manager.notes.values()):
        manager._quitting = True
        note.close()
    manager.main.hide()


# the normal size first, to compare with
m1, w1, _ = start(1.0, {})
app.processEvents()
row_1 = w1.list.sizeHintForRow(0)
bar_1 = w1.top_bar.height()
text_1 = w1.editor.body.document().firstBlock().layout().lineAt(0).height()
tools_1 = w1.editor.tools.height()
html_1 = m1.all_notes["a"]["html"]
check("at 100 % the window opens with its usual size (cut to the screen of the test)",
      w1.width() == min(DEFAULT_SIZE.width(), area.width() - 16) and w1.minimumWidth() == MIN_SIZE.width())
sticky_1 = m1.pop_out("b")
sticky_size_1 = (sticky_1.width(), sticky_1.height())
stop(m1)

m2, w2, path2 = start(1.34, {})
app.processEvents()
small = [w for kind in (QLabel, QToolButton, QPushButton, QLineEdit, QComboBox) for w in w2.findChildren(kind)
         if (w.ensurePolished(), w.font().pointSizeF())[1] < 16]
check("at 134 % no text of the main window is smaller than 16 pt", small == [])
check("the top bar, the rows of the list and the buttons are bigger by about the same factor",
      w2.top_bar.height() == 70 and bar_1 == 52 and 1.2 < w2.list.sizeHintForRow(0) / row_1 < 1.45
      and 1.2 < w2.editor.tools.height() / tools_1 < 1.45)
check("the window would open bigger, but never bigger than the screen",
      w2.width() == min(round(DEFAULT_SIZE.width() * 1.34), area.width() - 16) <= area.width()
      and w2.height() <= area.height() and area.contains(w2.pos()))
check("the smallest size grows too, but gives way to a small screen",
      w2.minimumWidth() == min(round(MIN_SIZE.width() * 1.34), w2.width()))
shown = w2.editor.body.document().firstBlock().layout().lineAt(0).height() / text_1
check(f"the letters of the note are shown bigger ({shown:.2f} times as high)", 1.25 < shown < 1.45)
check("the note itself is not changed: same saved text, letter size still 14",
      m2.all_notes["a"]["html"] == html_1 and m2.all_notes["a"]["font_size"] == 14
      and w2.editor.size_combo.currentText() == "14" and "font-size:14pt" in w2.editor.body.toHtml())
w2.editor.body.setPlainText("Pilot on board 0700")
m2._save_all()
saved = {n["id"]: n for n in NoteStore(path2).load()["notes"]}
check("what is typed at 134 % is saved at letter size 14, not 19",
      "font-size:14pt" in saved["a"]["html"] and "19pt" not in saved["a"]["html"] and saved["a"]["font_size"] == 14)
buttons = (w2.editor.bold_btn, w2.editor.italic_btn, w2.editor.size_combo, w2.editor.color_btn, w2.editor.pin_btn,
           w2.editor.sticky_btn, w2.editor.delete_btn)
check("every button of the note is in view at 134 %", all(w2.editor.tools.rect().contains(b.geometry()) for b in buttons))
check("search and New note fit beside each other at 134 %",
      w2.search.width() >= 80 and w2.new_btn.geometry().right() <= w2.list_pane.width())

sticky_2 = m2.pop_out("b")
app.processEvents()
check("a sticky note opens bigger by the factor",
      (sticky_2.width(), sticky_2.height()) == (round(300 * 1.34), round(240 * 1.34)) and sticky_size_1 == (300, 240))
check("its own letters and buttons are bigger",
      sticky_2.bold_btn.font().pointSize() == 16 and sticky_2.size_combo.font().pointSize() == 16
      and sticky_2.header.height() == round(40 * 1.34) and sticky_2.minimumWidth() == round(236 * 1.34))
check("every button of the sticky note is in view",
      all(sticky_2.toolbar.rect().contains(b.geometry()) for b in (sticky_2.bold_btn, sticky_2.italic_btn,
          sticky_2.size_combo, sticky_2.color_btn, sticky_2.delete_btn))
      and sticky_2.header.rect().contains(sticky_2.close_btn.geometry()))
check("its saved size stays the size at the normal text size",
      (sticky_2.to_dict()["width"], sticky_2.to_dict()["height"]) == (300, 240))
sticky_2.resize(round(400 * 1.34), round(300 * 1.34))
app.processEvents()
check("a new size given by the user is saved at the normal text size too",
      (sticky_2.to_dict()["width"], sticky_2.to_dict()["height"]) == (400, 300))
check("the pin of the sticky note is Keep on top", sticky_2.pin_btn.toolTip().startswith("Keep on top is off"))

how = m2.show_how_to()
about = m2.show_about()
app.processEvents()
check("How to use and About are bigger and stay on the screen",
      how.width() == min(round(520 * 1.34), area.width() - 16) and about.width() == round(420 * 1.34)
      and all(lbl.font().pointSizeF() >= 16 for lbl in about.findChildren(QLabel))
      and how.height() <= area.height() and about.height() <= area.height())
how.close()
about.close()

# place and size saved at one text size, opened at another
w2.showNormal()
w2.resize(700, 600)
w2.splitter.setSizes([320, 380])
app.processEvents()
w2._keep_state()
state = dict(m2.settings["main_window"])
kept = (w2.width(), w2.height())
check("the saved place of the window says at which text size it was saved",
      state["text_scale"] == 1.34 and (state["width"], state["height"]) == kept and kept[1] == 600)
stop(m2)

m3, w3, _ = start(1.34, {"main_window": state})
check("the same text size again: the same size", (w3.width(), w3.height()) == kept)
stop(m3)
m4, w4, _ = start(1.0, {"main_window": state})
check("back at 100 % the window is smaller by the factor", (w4.width(), w4.height()) == (max(640, round(kept[0] / 1.34)), round(kept[1] / 1.34)))
stop(m4)
old_state = {"x": 20, "y": 20, "width": 500, "height": 430, "maximized": False, "list_width": 200}
m5, w5, _ = start(1.34, {"main_window": old_state})
check("a size saved before 2.1.0 knew the text size grows once, by the factor",
      w5.height() == round(430 * 1.34) and w5.width() == max(w5.minimumWidth(), round(500 * 1.34)))
stop(m5)

# ----- the search marks the words it found, and the marks are never saved -----
m6, w6, path6 = start(1.0, {})
app.processEvents()
before_html = m6.all_notes["a"]["html"]
before_stamp = m6.all_notes["a"]["updated_at"]
w6.search.setText("pilot")
check("the search marks every place of the word in the open note, any letter case", w6.editor.marked_count() == 3)
marks = w6.editor.body.extraSelections()
check("a mark is the found word itself", [m.cursor.selectedText().lower() for m in marks] == ["pilot"] * 3)
w6.search.setText("pilot ladder")
check("with two words both are marked", w6.editor.marked_count() == 4)
w6.select("b")
check("another note chosen during a search is marked too", w6.editor.note_id == "b" and w6.editor.marked_count() == 3)
w6.select("a")
m6._on_editor_changed()
m6._save_all()
saved = {n["id"]: n for n in NoteStore(path6).load()["notes"]}
check("the marks are not in the saved note", saved["a"]["html"] == before_html and "#ffb74d" not in json.dumps(saved).lower()
      and "background" not in saved["a"]["html"])
check("marking does not count as a change", saved["a"]["updated_at"] == before_stamp and not m6._editor_dirty)
check("the note as the program holds it has no mark either", "#ffb74d" not in w6.editor.body.toHtml().lower())
w6.activateWindow()
w6.search.setFocus()
app.processEvents()
QTest.keyClick(w6.search, Qt.Key_Escape)
check("Esc clears the search and the marks", w6.search.text() == "" and w6.editor.marked_count() == 0)
w6.search.setText("zzz")
check("a word that is nowhere marks nothing", w6.editor.marked_count() == 0)
w6.editor.body.setPlainText("Bosun Peña 🙂 relief for AB PENA")
w6.search.setText("pena")
check("a word with an accent is marked too, also after an emoji",
      [m.cursor.selectedText() for m in w6.editor.body.extraSelections()] == ["Peña", "PENA"])
w6.search.setText("pilot")
w6.editor.body.setPlainText("The pilot is on board")
m6._save_all()
saved = {n["id"]: n for n in NoteStore(path6).load()["notes"]}
check("text typed while a search is on is saved clean",
      "background" not in saved["a"]["html"] and saved["a"]["text"] == "The pilot is on board")
w6.search.clear()
stop(m6)
theme.set_scale(1.0)
print(f"\nAll {passed} checks passed. Text size and search marks.")
