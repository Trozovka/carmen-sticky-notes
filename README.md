# Kantan Notes

Notes that stay on your desktop, for Windows. Each note is a small window. Pin it and it stays above every other program. Free, offline, no account.

It was called Simple Sticky Notes before version 2.0.0.

By John Winsome Munar, Master Mariner. [captainmunar.com](https://captainmunar.com)

<img src="assets/app-icon-512.png" width="96" alt="Kantan Notes icon">

![A note, and the Notes List in the day look and the night look](docs/kantan-notes.png)

## What it is

- Several notes at once. Each note is its own small window.
- A pin on every note. Pin on: the note stays above other windows. Pin off: it is a normal window.
- Bold, italic, and letter sizes from 10 to 72.
- Seven paper colours: yellow, green, pink, purple, blue, grey, charcoal.
- It saves by itself. Text, place, size and colour are back the next time you start it.
- A Notes List with all your notes, in a day look or a night look.
- Undo for a deleted note.
- Your notes stay on your computer. The app goes online only when you click "Check for updates".

## For seafarers and office use

### Start it

1. Download `Kantan Notes.exe` (see Download below).
2. Double-click it. Nothing else needs to be installed.
3. If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. Windows shows this because the program is not signed.

### How to use

- **The icon next to the clock.** The app has no button on the taskbar. Its icon sits next to the clock. If you do not see it, click the small arrow there. Double-click the icon to open the Notes List. Right-click it for New Note, Notes List and Quit.
- **Write.** Type in a note. Select text and use B, I and the size list at the bottom of the note.
- **Move and resize.** Drag a note by its top strip. Drag an edge or a corner to resize it.
- **The pin.** It is at the top left of every note. Pin on: the note stays above other windows. Pin off: other windows can cover it. The Notes List has the same pin.
- **New note.** Click the plus on a note or on the Notes List.
- **Colours.** Click the colour button at the bottom of a note and pick a colour. A right-click on the note does the same.
- **Close.** The cross closes a note. The note is kept. Open it again from the Notes List.
- **Delete and Undo.** The bin deletes a note at once. "Note deleted. Undo" then shows for 8 seconds. Click **Undo** and the note is back as it was.
- **Quit.** Right-click the icon next to the clock and choose Quit. Your notes are kept.

### The settings menu

Click the gear at the top right of the Notes List.

- **How to use.** The same guide as above, inside the app.
- **Day / Night.** Choose Day, Night or Same as Windows. The paper colour of each note stays as you chose it. Here you also set the colour of new notes.
- **Check for updates.** Tells you if a newer version is ready. It needs internet. Without it the app says "Could not check. Try again when online."
- **Suggest an improvement.** Write what you would like. The app opens your own mail program with the mail ready. The app itself sends nothing.
- **About.** The version, the maker and the contact details.

### Where the notes are kept

On your computer only, in this file:

`%LOCALAPPDATA%\Kantan Notes\notes_data.json`

Copy this file if you want a backup. The app also keeps the save before the last one beside it, as `notes_data.json.bak`.

Only one copy of the app runs. If you start it again, the running copy shows your notes.

### If you used Simple Sticky Notes

Start Kantan Notes once. It copies your old notes by itself, one time. The old notes file stays where it was, in `%LOCALAPPDATA%\Simple Sticky Notes\`, as a backup. After that, use only Kantan Notes. The two apps do not share notes. You can delete the old `Simple Sticky Notes.exe` and its Desktop shortcut.

## Download

Get `Kantan Notes.exe` from [GitHub Releases](https://github.com/Trozovka/simple-sticky-notes/releases/latest).

Questions and ideas: hello@captainmunar.com

## For developers

Python 3.12 or newer and PySide6 (Qt). The app must run with a Windows Python, not inside WSL. Staying above other windows is done by Windows itself.

### Run

```
git clone https://github.com/Trozovka/simple-sticky-notes.git
cd simple-sticky-notes
pip install -r requirements.txt
python main.py
```

Run from source, the notes are kept in `notes_data.json` beside `main.py`, not in `%LOCALAPPDATA%`.

`create-desktop-shortcut.ps1` puts a "Kantan Notes" shortcut on the Desktop that starts the app from this folder. `remove-desktop-shortcut.ps1` takes it away.

### Test

The tests need no screen. They use temporary files only and never read your own notes.

```
set QT_QPA_PLATFORM=offscreen
python tests\smoke_test.py
python tests\test_storage_safety.py
python tests\test_single_instance.py
python tests\test_wording.py
```

To look at the windows without starting the app, draw them into pictures:

```
python tools\make_previews.py C:\Users\Public\kantan-notes-preview
```

### Build

```
.\build-exe.ps1
```

The result is `dist\Kantan Notes.exe`.

The icon is drawn in `assets\app-icon.svg`. After a change, run `python tools\make_icon.py` (needs Pillow) to make the PNG and the `.ico` again.

### Where things are

| File | What it does |
|---|---|
| `main.py` | Start, one copy only |
| `stickynotes/note_window.py` | One note |
| `stickynotes/note_manager.py` | All notes, saving, the icon next to the clock |
| `stickynotes/panels.py` | Notes List, settings menu, How to use, Day / Night, updates, suggestion, About |
| `stickynotes/chrome.py` | Window header, resize from the edges, keeping a window on a connected screen |
| `stickynotes/theme.py` | The day and night colours. The sister apps use the same values |
| `stickynotes/icons.py` | The small icons, drawn in code |
| `stickynotes/storage.py` | The notes file: safe saving, backup, the one-time copy from the old names |
| `stickynotes/update_check.py` | Check for updates |

The note font is JetBrains Mono, packed with the app under the SIL Open Font License (`assets/fonts/OFL.txt`).

## Licence

GPLv3, see [LICENSE](LICENSE). Copyright (C) 2026 John Winsome Munar.

You may read, build, change and share this code. If you pass on or publish a changed version, you must publish your source code under the same licence and keep the copyright notice.

Versions before 2.0.0 were under the MIT licence, and those copies stay under it.

The name Kantan Notes and the icon are not covered by the licence. A changed version must use its own name and icon.

Keywords: sticky notes Windows, desktop notes, always on top notes, pinned notes, open source notes app, offline notes, day and night look, Python PySide6.
