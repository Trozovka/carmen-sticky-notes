"""Smoke test without a screen. Run from the repo root on Windows:

    set QT_QPA_PLATFORM=offscreen
    python tests\\smoke_test.py

It opens notes in memory only and saves to a temporary file; the user's own notes are never touched.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QRect, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFontInfo  # noqa: E402
from PySide6.QtWidgets import QApplication, QLabel, QToolButton  # noqa: E402

from stickynotes import __version__  # noqa: E402
from stickynotes.fonts import load_note_fonts  # noqa: E402
from stickynotes.note_manager import NoteManager  # noqa: E402
from stickynotes import APP_NAME, icons, theme, update_check  # noqa: E402
from stickynotes.chrome import main_screen, place_on_screen  # noqa: E402
from stickynotes.palette import PALETTE  # noqa: E402
from stickynotes.panels import (  # noqa: E402
    AboutPanel,
    SuggestPanel,
    UpdatePanel,
    suggestion_mail_url,
)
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
load_note_fonts()
tmp = Path(tempfile.mkdtemp()) / "notes_data.json"

manager = NoteManager(app, data_path=tmp)   # never the user's own file
check("the test uses its own notes file", manager.store.path == tmp)
manager.settings = {}

# a new note, in the packed font at size 14
note = manager.create_note() or next(iter(manager.notes.values()))
check("a new note opens", len(manager.notes) == 1)
note.body.setPlainText("Pilot on board 0612")
font = note.body.currentFont()
check("the note font is JetBrains Mono (packed with the app)", "JetBrains Mono" in QFontInfo(font).family())
check("the note font size is 14", round(font.pointSizeF()) == 14)

# the font stays after the note is emptied
note.body.clear()
note.body.setPlainText("again")
check("the font stays after a note is emptied", "JetBrains Mono" in QFontInfo(note.body.currentFont()).family())

# pin on and off
check("a new note is pinned on top", note.to_dict()["always_on_top"] is True)
note.pin_btn.setChecked(False)
note._toggle_pin()
check("unpinning is kept", note.to_dict()["always_on_top"] is False)
check("the pin says what it does", "Not pinned" in note.pin_btn.toolTip())

# the smallest size keeps every button
note.resize(100, 100)
check("a note cannot be made narrower than 236", note.width() >= 236)
check("the bin is on the note", note.delete_btn.toolTip() == "Delete this note")

# save and read back
manager._on_note_changed(note.note_id)
manager._save_all()
back = NoteStore(tmp).load()
check("the note is saved", len(back["notes"]) == 1 and "again" in back["notes"][0]["html"])
check("the saved file is plain JSON", isinstance(json.loads(tmp.read_text(encoding="utf-8")), dict))

# a second note, then the bin deletes only that one
second = manager.create_note() or [n for n in manager.notes.values() if n is not note][0]
check("a second note opens", len(manager.all_notes) == 2)
manager.delete_note(second.note_id)
manager._save_all()
check("the bin deletes only that note", [n["id"] for n in NoteStore(tmp).load()["notes"]] == [note.note_id])

# an old note (Calibri 12, before 1.5.0) is moved to the new font once
old = manager._add_note(data={"html": "<p style='font-family:Calibri; font-size:12pt'>old note</p>", "font_size": 12})
check("an old note is moved to the new font", "JetBrains Mono" in QFontInfo(old.body.currentFont()).family())

# Undo: a deleted note comes back exactly as it was
manager._forget_deleted()        # the note deleted above is past its 8 seconds
third = manager._add_note(data={"color": "blue", "x": 140, "y": 150, "width": 300, "height": 240, "always_on_top": False})
third.body.setPlainText("ETA pilot station 1430")
third._select_font_size(18)
third._apply_font_size()
manager._on_note_changed(third.note_id)
manager.flush()
before = dict(manager.all_notes[third.note_id])
before_order = list(manager.all_notes)
tid = third.note_id
manager.delete_note(tid)          # no question is asked any more
manager._save_all()
check("the note goes at once, with no question", tid not in manager.all_notes and tid not in manager.notes)
check("the deleted note is not in the saved file", tid not in [n["id"] for n in NoteStore(tmp).load()["notes"]])
bar = manager._undo_bar
check('"Note deleted." with an Undo button shows', bar is not None and bar.isVisible()
      and bar.label.text() == "Note deleted." and bar.undo_btn.text() == "Undo")
bar.undo_btn.click()
app.processEvents()
manager._save_all()
back_note = manager.notes.get(tid)
check("Undo opens the note again", back_note is not None and back_note.isVisible())
now = back_note.to_dict()
check("Undo brings back the text", "ETA pilot station 1430" in back_note.body.toPlainText())
check("Undo brings back colour, place, size, pin and font size",
      all(now[k] == before[k] for k in ("color", "x", "y", "width", "height", "always_on_top", "font_size")))
check("the note font is still JetBrains Mono after Undo", "JetBrains Mono" in QFontInfo(back_note.body.currentFont()).family())
check("the note is back in the same place in the list", list(manager.all_notes) == before_order)
check("the note is back in the saved file", tid in [n["id"] for n in NoteStore(tmp).load()["notes"]])
check("the Undo bar goes away after Undo", not bar.isVisible())

# Undo also works when the deleted note was the only one open, and for a note deleted from the list while closed
for n in list(manager.notes.values()):
    n.close()
app.processEvents()
check("no note is open", len(manager.notes) == 0)
manager.delete_note(tid)
check("a closed note can be deleted", tid not in manager.all_notes and manager._undo_bar.isVisible())
manager.undo_delete()
check("Undo brings a closed note back without opening it", tid in manager.all_notes and tid not in manager.notes)

# two deletes: Undo twice brings both back; after the time is up nothing comes back
ids = list(manager.all_notes)[:2]
manager.delete_note(ids[0]); manager.delete_note(ids[1])
manager.undo_delete(); manager.undo_delete()
check("two deleted notes both come back, in order", list(manager.all_notes)[:2] == ids)
manager.delete_note(ids[0])
manager._undo_timer.timeout.emit()   # the 8 seconds are over
check("after the time is up the bar is gone and the note stays deleted",
      not manager._undo_bar.isVisible() and manager.undo_delete() is None and ids[0] not in manager.all_notes)
check("the time for Undo is 8 seconds", manager._undo_timer.interval() == 8000)

# ===== 2.0.0: Kantan Notes =====

# the name, and nothing of the old header text
plain = manager._add_note(data={"color": "yellow", "x": 60, "y": 60, "width": 300, "height": 240,
                                "html": "<p>Bunker survey Tuesday</p>", "updated_at": 1000.0})
app.processEvents()
check("the note window is called Kantan Notes", plain.windowTitle() == "Kantan Notes" == APP_NAME)
check("the note has no title text in its header", plain.header.findChildren(QLabel) == [])
texts = [b.text() for b in plain.findChildren(QToolButton)]
check("no button of a note uses a text sign or emoji as its icon", sorted(t for t in texts if t) == ["B", "I"])
check("every icon button of a note has a drawn icon",
      all(not b.icon().isNull() for b in (plain.pin_btn, plain.new_btn, plain.notes_list_btn, plain.close_btn,
                                          plain.color_btn, plain.delete_btn)))

# the pin is at the far left of the note
head = plain.header.layout()
check("the pin is the first thing in the note header", head.itemAt(0).widget() is plain.pin_btn)
check("the pin is left of every other header button",
      all(plain.pin_btn.x() < b.x() for b in (plain.new_btn, plain.notes_list_btn, plain.close_btn)))
on_look = (plain.pin_btn.styleSheet(), plain.pin_btn.icon().pixmap(18, 18).toImage())
plain.pin_btn.click()
off_look = (plain.pin_btn.styleSheet(), plain.pin_btn.icon().pixmap(18, 18).toImage())
check("pin on and pin off look different (frame and icon)", on_look[0] != off_look[0] and on_look[1] != off_look[1])
check("pin off is a normal window, pin on stays on top",
      on_look[0] != "" and not (plain.windowFlags() & Qt.WindowStaysOnTopHint) and plain.isVisible())
plain.pin_btn.click()
check("pin on again puts the note back on top", bool(plain.windowFlags() & Qt.WindowStaysOnTopHint))

# "last changed" moves only for a real change; a resize does not build the HTML again
manager.flush()
html_builds = []
real_to_html = plain.body.toHtml
plain.body.toHtml = lambda: (html_builds.append(1), real_to_html())[1]
for step in range(20):
    plain.resize(300 + step * 5, 240 + step * 3)
    app.processEvents()
plain.move(90, 95)
app.processEvents()
check("a resize marks the note for saving", plain.note_id in manager._dirty)
manager.flush()
saved = manager.all_notes[plain.note_id]
check("the new size and place are kept", (saved["width"], saved["height"], saved["x"], saved["y"]) == (395, 297, 90, 95))
check("open, resize, move and pin do not touch 'last changed'", saved["updated_at"] == 1000.0)
check("a resize does not build the HTML again", html_builds == [])
plain.resize(395, 297)
app.processEvents()
check("the same size again is not a change", plain.note_id not in manager._dirty)
plain._toggle_bold()          # bold with nothing selected changes no text
manager.flush()
check("a click that changes no text does not touch 'last changed'", manager.all_notes[plain.note_id]["updated_at"] == 1000.0)
plain.body.setPlainText("Bunker survey Wednesday")
manager.flush()
after_text = manager.all_notes[plain.note_id]["updated_at"]
check("new text moves 'last changed'", after_text > 1000.0 and html_builds == [1])
plain._updated_at = 2000.0
plain._apply_color("yellow", persist=True)
check("the same colour again is not a change", plain.to_dict()["updated_at"] == 2000.0)

# the colour button on the note
menu = plain.color_menu()
check("the colour button offers the seven colours",
      [a.text() for a in menu.actions()] == ["Yellow", "Green", "Pink", "Purple", "Blue", "Grey", "Charcoal"])
check("the colour button says what it does", plain.color_btn.toolTip() == "Colour of this note")
menu.actions()[4].trigger()
manager.flush()
check("picking a colour changes the note and 'last changed'",
      manager.all_notes[plain.note_id]["color"] == "blue" and manager.all_notes[plain.note_id]["updated_at"] > 2000.0)

# a note saved on a screen that is gone opens on the main screen
area = main_screen()
lost = manager._add_note(data={"x": -9000, "y": -9000, "width": 260, "height": 260, "html": "<p>lost</p>"})
check("a note saved off every screen opens on the main screen", area.contains(lost.pos()))
two = [QRect(0, 0, 1920, 1040), QRect(1920, 0, 1920, 1040)]
check("a note on the second screen stays there",
      place_on_screen(QRect(2500, 300, 260, 260), two, two[0]).x() == 2500)
check("with the second screen gone it comes to the main screen",
      two[0].contains(place_on_screen(QRect(2500, 300, 260, 260), two[:1], two[0])))
check("a note with only a sliver in view also comes back",
      two[0].contains(place_on_screen(QRect(1900, 1030, 260, 260), two[:1], two[0])))

# the colours of day and night
check("day colours are the agreed ones",
      [theme.DAY[k] for k in ("bg", "surface", "text", "muted", "line", "teal", "accent")]
      == ["#F7F5F0", "#FFFFFF", "#1F2A30", "#5A6B73", "#D9DEE1", "#00695C", "#E8590C"])
check("night colours are the agreed ones",
      [theme.NIGHT[k] for k in ("bg", "surface", "text", "muted", "line", "teal", "accent")]
      == ["#1E272C", "#263238", "#ECEFF1", "#9FB3BD", "#37474F", "#4DB6AC", "#FF7043"])
check("Day, Night and Same as Windows give the right colours",
      theme.tokens_for("day") is theme.DAY and theme.tokens_for("night") is theme.NIGHT
      and theme.tokens_for("system", system_night=True) is theme.NIGHT
      and theme.tokens_for("system", system_night=False) is theme.DAY)


def contrast(a, b):
    def lum(c):
        parts = [QColor(c).redF(), QColor(c).greenF(), QColor(c).blueF()]
        parts = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


check("text is easy to read in both looks (contrast 4.5 or more)",
      all(contrast(t[fg], t[bg]) >= 4.5 for t in (theme.DAY, theme.NIGHT)
          for fg, bg in (("text", "bg"), ("text", "surface"), ("muted", "bg"), ("muted", "surface"),
                         ("teal", "surface"), ("on_teal", "teal"))))

# the Notes List
manager._on_settings_changed({"look": "day"})
panel = manager.show_notes_list()
app.processEvents()
check("the Notes List has its own header and its own colours",
      panel.header.objectName() == "panelHeader" and bool(panel.windowFlags() & Qt.FramelessWindowHint)
      and theme.DAY["bg"] in panel.styleSheet() and theme.DAY["text"] in panel.styleSheet())
check("the list pin is the first thing at the far left",
      panel.left_slot.itemAt(0).widget() is panel.pin_btn and panel.pin_btn.x() < panel.title_label.x()
      and panel.pin_btn.x() < panel.new_btn.x())
check("the gear is at the top right, before the close button",
      panel.new_btn.x() < panel.settings_btn.x() < panel.close_btn.x())
check("the list starts pinned on top", panel.pin_btn.isChecked() and bool(panel.windowFlags() & Qt.WindowStaysOnTopHint))
list_on = panel.pin_btn.icon().pixmap(20, 20).toImage()
panel.pin_btn.click()
app.processEvents()
check("the list pin can be switched off: a normal window", not (panel.windowFlags() & Qt.WindowStaysOnTopHint))
check("the list is still shown after unpinning", panel.isVisible())
check("the list pin looks different when off", panel.pin_btn.icon().pixmap(20, 20).toImage() != list_on
      and "Not pinned" in panel.pin_btn.toolTip())
manager._save_all()
check("the list pin is saved in the settings", NoteStore(tmp).load()["settings"]["list_on_top"] is False)
check("the list shows every note", len(panel.rows) == len(manager.all_notes))
check("the list shows when a note was last changed", all(r.changed_label.full_text().startswith("Changed ") for r in panel.rows))
check("no button of the list uses a text sign or emoji", all(b.text() == "" and not b.icon().isNull()
                                                           for b in panel.findChildren(QToolButton)))
check("the settings menu has the five items in the agreed order",
      [a.text() for a in panel.settings_menu.actions()]
      == ["How to use", "Day / Night", "Check for updates", "Suggest an improvement", "About"])

# an open list follows the notes
panel.show_front()
first_rows = list(panel.rows)
manager._save_all()
check("a save with no change leaves the rows of the list alone", panel.rows == first_rows)
plain.body.setPlainText("Bunker survey Thursday")
manager._save_all()
check("an open list shows new text after the save, newest first",
      panel.rows[0].note_id == plain.note_id and panel.rows[0].text_label.full_text() == "Bunker survey Thursday")

# night: readable, and a charcoal note keeps its colour square in view
dark = manager._add_note(data={"color": "charcoal", "x": 40, "y": 40, "html": "<p>night watch</p>"})
manager._on_settings_changed({"look": "night"})
app.processEvents()
check("Night changes the list at once", panel._tokens is theme.NIGHT and theme.NIGHT["bg"] in panel.styleSheet())
row = next(r for r in panel.rows if r.note_id == dark.note_id)
image = row.swatch.grab().toImage()
edge, middle = image.pixelColor(9, 0), image.pixelColor(9, 9)
check("the charcoal square has a line around it that shows at night",
      middle.name().upper() == PALETTE["charcoal"]["body"] and contrast(edge.name(), theme.NIGHT["surface"]) >= 3)
check("the look is saved", (manager._save_all(), NoteStore(tmp).load()["settings"]["look"])[1] == "night")
check("the paper colour of a note does not follow day or night", PALETTE["charcoal"]["body"] in dark.frame.styleSheet() and PALETTE["blue"]["body"] in plain.frame.styleSheet())

# a new start reads the list pin and the look back
second_manager = NoteManager(app, data_path=tmp)
second_manager.tray.hide()
second_manager.settings = NoteStore(tmp).load()["settings"]
second_manager.apply_look()
second_list = second_manager.show_notes_list()
check("after a new start the list is still unpinned and still in the night look",
      not second_list.pin_btn.isChecked() and not (second_list.windowFlags() & Qt.WindowStaysOnTopHint)
      and second_list._tokens is theme.NIGHT)
second_list.close()
second_manager._save_timer.stop()

# Day / Night window
look = manager.show_look()
check("Day / Night offers Day, Night and Same as Windows",
      [b.text() for b in look.look_buttons.values()] == ["Day", "Night", "Same as Windows"]
      and look.look_buttons["night"].isChecked())
look.look_buttons["day"].click()
check("choosing Day is used at once", manager.tokens is theme.DAY and panel._tokens is theme.DAY and look._tokens is theme.DAY)
look.color_buttons["green"].click()
check("the colour of new notes is set in the same window", manager.settings["default_color"] == "green")
manager._on_settings_changed({"default_color": "yellow"})

# How to use
how = manager.show_how_to()
page = " ".join(text for _, text in how.sections)
check("How to use has that title and no subtitle", how.title_label.text() == "How to use" == how.windowTitle())
check("How to use tells about the icon, pin, colours, Undo, the notes file and one copy",
      all(word in page for word in ("Double-click the icon", "pin at the top left", "colour button", "Undo",
                                    str(tmp), "Only one copy")))

# Suggest an improvement: only a ready mail, nothing is sent by the app
url = suggestion_mail_url("Add a search box", "master@example.com")
check("the suggestion is a ready mail to hello@captainmunar.com",
      url.startswith("mailto:hello@captainmunar.com?subject=Kantan%20Notes%20suggestion")
      and "Add%20a%20search%20box" in url and "Reply%20to%3A%20master%40example.com" in url)
check("without an email no reply line is added", "Reply" not in suggestion_mail_url("Add a search box"))
opened = []
form = SuggestPanel(opener=lambda u: (opened.append(u), True)[1])   # the test never opens a mail program
form.send_btn.click()
check("an empty suggestion opens nothing and asks for a few words",
      opened == [] and form.status.text() == "Please write a few words first.")
form.text.setPlainText("x" * 1300)
form.send_btn.click()
check("a text too long for a mail link is not cut in silence", opened == [] and "shorter" in form.status.text())
form.text.setPlainText("Add a search box")
form.send_btn.click()
check("Send by email opens the mail program once, with the text",
      len(opened) == 1 and "Add%20a%20search%20box" in opened[0] and "mail program was opened" in form.status.text())
form.close()

# Check for updates: no internet in the test, the answers are made up
newer = {"kantan-notes": {"version": "9.0.0", "url": "https://example.invalid/latest"}}
same = {"kantan-notes": {"version": __version__, "url": "https://example.invalid/latest"}}
check("a newer version in the list is reported", update_check.check_for_update(lambda: newer)["status"] == "update_available")
check("the same version is 'newest'", update_check.check_for_update(lambda: same)["status"] == "up_to_date")
check("a list without this app is 'could not check'",
      update_check.check_for_update(lambda: {"simple-pdf-editor": {}})["status"] == "error")


def no_internet():
    raise OSError("offline")


check("no internet is 'could not check', in plain words",
      update_check.result_text(update_check.check_for_update(no_internet)) == "Could not check. Try again when online.")
check("the list is asked for the key kantan-notes with a time limit",
      update_check.VERSIONS_KEY == "kantan-notes" and 0 < update_check.TIMEOUT_S <= 10
      and update_check.VERSIONS_URL.endswith("/Trozovka/app-versions/main/versions.json"))

import time  # noqa: E402


def slow_newer():
    time.sleep(0.6)
    return newer


went_to = []
box = UpdatePanel(fetch=slow_newer, opener=lambda u: (went_to.append(u), True)[1])
started = time.time()
box.check()
check("the check does not hold the window", time.time() - started < 0.3 and box.status.text() == "Checking...")
deadline = time.time() + 10
while box.checker.busy() or box.status.text() == "Checking...":
    app.processEvents()
    if time.time() > deadline:
        break
check("a newer version shows with a button to the download page",
      "Version 9.0.0 is ready" in box.status.text() and not box.download_btn.isHidden())
box.download_btn.click()
check("the button opens the download page", went_to == ["https://example.invalid/latest"])
offline_box = UpdatePanel(fetch=no_internet, opener=lambda u: True)
offline_box.check()
deadline = time.time() + 10
while offline_box.status.text() == "Checking..." and time.time() < deadline:
    app.processEvents()
check("no internet shows 'Could not check. Try again when online.' and no download button",
      offline_box.status.text() == "Could not check. Try again when online." and offline_box.download_btn.isHidden())

# icons
drawn = [n for n in icons.NAMES if any(icons.pixmap(n, "#1F2A30", 24).toImage().pixelColor(x, y).alpha() > 200
                                       for x in range(24) for y in range(24))]
check("no small icon is empty", drawn == list(icons.NAMES))
gear = icons.pixmap("gear", "#000000", 48).toImage()
check("the gear has a hole in the middle and teeth around it",
      gear.pixelColor(24, 24).alpha() == 0 and gear.pixelColor(24, 12).alpha() > 200 and gear.pixelColor(24, 5).alpha() > 200
      and gear.pixelColor(31, 6).alpha() < 60)
sizes = sorted(s.width() for s in icons.app_icon().availableSizes())
check("the app icon has every size from 16 to 256", sizes == [16, 24, 32, 48, 64, 128, 256])
check("the icon next to the clock is the app icon", manager.tray.icon().cacheKey() == icons.app_icon().cacheKey()
      or sorted(s.width() for s in manager.tray.icon().availableSizes()) == sizes)
check("the icon next to the clock says Kantan Notes", manager.tray.toolTip() == "Kantan Notes")
check("the menu of the icon has New Note, Notes List and Quit",
      [a.text() for a in manager._tray_menu.actions() if a.text()] == ["New Note", "Notes List", "Quit"])

# About: plain, like the other apps
about = AboutPanel()
lines = [w.text() for w in about.findChildren(QLabel)]
check("About shows the version", f"Version {__version__}" in lines)
check("About has the agreed lines and nothing else", lines == [
    "About Kantan Notes",
    "Kantan Notes",
    f"Version {__version__}",
    "Notes that stay on your desktop. They are kept on this computer only.",
    "Made by John Winsome Munar, Master Mariner",
    about.website_label.text(),
    about.email_label.text(),
    "Open source, GPLv3",
])
check("the website and the email can be clicked",
      'href="https://captainmunar.com"' in about.website_label.text() and about.website_label.openExternalLinks()
      and 'href="mailto:hello@captainmunar.com"' in about.email_label.text() and about.email_label.openExternalLinks())
check("the version is 2.0.0", __version__ == "2.0.0")
manager._save_timer.stop()
manager.tray.hide()
print(f"\nAll {passed} checks passed. Version {__version__}.")
