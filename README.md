# Munar Notes

Notes for Windows, with a list, a search box and sticky notes. Free, offline, no account.

It was called Simple Sticky Notes before version 2.0.0.

By John Winsome Munar, Master Mariner. [captainmunar.com](https://captainmunar.com)

<img src="assets/app-icon-512.png" width="96" alt="Munar Notes icon">

![The main window: the list of notes on the left, the chosen note on the right](docs/munar-notes.png)

## What it is

- One window with all your notes. The list is on the left, the note you chose is on the right.
- Search as you type, in titles and in text. The found words are marked in the open note.
- Pinned notes stay at the top of the list. The other notes follow, the one changed last first.
- Any note can be a sticky note: a small window of its own that can stay above every other program.
- Bold, italic, and letter sizes from 10 to 72.
- Seven paper colours: yellow, green, pink, purple, blue, grey, charcoal.
- It follows the Windows "Text size" setting (Settings, Accessibility): bigger text in Windows gives bigger text and buttons in the app.
- It saves by itself. Text, place, size and colour are back the next time you start it.
- Undo for a deleted note.
- Keys for everything you do often.
- It opens fast. A second start shows the running copy at once.
- Your notes stay on your computer. The app goes online only when you click "Check for updates".

## For seafarers, students and office use

### Install it

1. Download `MunarNotesSetup.exe` (see Download below).
2. Double-click it. If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. Windows shows this because the program is not signed.
3. Setup asks for the folder. Keep the one it shows or choose another one, for example on drive D.
4. Start Munar Notes from the Desktop or from the Start menu.

An update is installed the same way, over the old one. Your notes are kept.

### How to use

- **Write.** Click a note in the list. It opens on the right. Type. It saves by itself. The first line of a note is its title in the list.
- **New note.** Click **New note** or press Ctrl+N.
- **Search.** Type in the search box. The list shows only the notes with these words, in the title or in the text, and marks these words in the open note. Press Esc to see all notes again.
- **Pin.** **Pin** keeps a note at the top of the list.
- **Sticky note.** **Sticky note** opens the note in a small window of its own. It stays on your desktop while you work in other programs. Drag it by its top strip. Drag an edge or a corner to resize it. **Keep on top**, the pin at the top left of a sticky note, keeps it above other windows. The cross closes the sticky note. The note is kept, and it is back in the main window.
- **Letters and colours.** B is bold, I is italic, the number is the letter size. The colour button changes the paper colour of the note.
- **Delete and Undo.** **Delete** removes a note at once. "Note deleted. Undo" then shows for 8 seconds. Click **Undo** and the note is back as it was.
- **Close.** Closing the window does not stop the program. Its icon stays next to the clock. Click the icon to open the window again.
- **Quit.** Right-click the icon next to the clock and choose Quit. Your notes are kept.

### Keys

| Key | What it does |
|---|---|
| Ctrl+N | New note |
| Ctrl+F | Search |
| Esc | Clear the search |
| Ctrl+Tab | Next note |
| Ctrl+Shift+Tab | Note before |
| Ctrl+P | Pin or unpin the note |
| Ctrl+O | Open the note as a sticky note |
| Ctrl+B, Ctrl+I | Bold, italic |
| Delete | Delete the note chosen in the list |
| Ctrl+Z | Undo the delete, when the list is in use |
| Ctrl+W | Close the window |
| F1 | How to use |

In the search box, Enter opens the first note found and the Down arrow goes into the list.

### The settings menu

Click the gear at the top right.

- **How to use.** The same guide as above, inside the app.
- **Colour of new notes.** The paper colour a new note starts with.
- **Check for updates.** Tells you if a newer version is ready. It needs internet. Without it the app says "Could not check. Try again when online."
- **Suggest an improvement.** Write what you would like. The app opens your own mail program with the mail ready. The app itself sends nothing.
- **About.** The version, the maker, the contact details and the link to the source code.

### Where the notes are kept

On your computer only, in this file:

`%LOCALAPPDATA%\Munar Notes\notes_data.json`

Copy this file if you want a backup. The app also keeps the save before the last one beside it, as `notes_data.json.bak`.

The notes are not in the program folder. An update or an uninstall does not touch them.

Only one copy of the app runs. If you start it again, the running copy shows its window.

### If you used an older version

Version 2.0.0 had the name Kantan Notes and was one file with no installer. Install Munar Notes and start it once. It copies your notes and settings by itself, one time. The old notes file stays where it was, as a backup. Then delete the old exe file and its shortcut, and use only Munar Notes.

From Simple Sticky Notes it is the same: start Munar Notes once and your old notes are in the list. The old notes file stays in `%LOCALAPPDATA%\Simple Sticky Notes\`, as a backup. You can delete the old `Simple Sticky Notes.exe` and its Desktop shortcut.

If you used more than one of the old programs, the notes of all of them are brought together. No note is left behind and no note is there twice.

## Download

Get `MunarNotesSetup.exe` from [GitHub Releases](https://github.com/Trozovka/munar-notes/releases/latest).

Questions and ideas: hello@captainmunar.com

## For developers

Python 3.12 or newer and PySide6 (Qt). The app must run with a Windows Python, not inside WSL. Staying above other windows is done by Windows itself.

### Run

```
git clone https://github.com/Trozovka/munar-notes.git
cd munar-notes
pip install -r requirements.txt
python main.py
```

Run from source, the notes are kept in `notes_data.json` beside `main.py`, not in `%LOCALAPPDATA%`.

`create-desktop-shortcut.ps1` puts a "Munar Notes" shortcut on the Desktop that starts the app from this folder. `remove-desktop-shortcut.ps1` takes it away.

### Test

The tests need no screen. They use temporary files only and never read your own notes.

```
set QT_QPA_PLATFORM=offscreen
python tests\test_notebook.py
python tests\test_storage_safety.py
python tests\test_single_instance.py
python tests\smoke_test.py
python tests\test_main_window.py
python tests\test_text_size.py
python tests\test_wording.py
```

To look at the windows without starting the app, draw them into pictures:

```
python tools\make_previews.py C:\Users\Public\munar-notes-preview
```

### Build

```
.\build-exe.ps1
```

It makes two things:

- `dist\MunarNotes\MunarNotes.exe`, the program as a folder (PyInstaller, `MunarNotes.spec`).
- `installer_output\MunarNotesSetup.exe`, the installer (Inno Setup 6, `installer.iss`). This is the file to share.

Up to 2.0.0 the program was one big exe. Such a file unpacks itself on every start, and that took seconds. The folder build starts at once. `MunarNotes.spec` also leaves out the parts of Qt the app does not use.

To measure a start, from the process to the first window, with made-up notes in a temporary folder:

```
python tools\startup_time.py dist\MunarNotes\MunarNotes.exe
```

The icon is drawn in `assets\app-icon.svg`. After a change, run `python tools\make_icon.py` (needs Pillow) to make the PNG and the `.ico` again. `python tools\make_chevrons.py` makes the two small arrows of the letter-size list.

### Where things are

| File | What it does |
|---|---|
| `main.py` | Start. A second start hands over to the running copy before Qt is loaded |
| `stickynotes/main_window.py` | The main window: top bar, list, search, the note on the right, keys |
| `stickynotes/notebook.py` | Title, order and search of the list. No Qt |
| `stickynotes/note_window.py` | A sticky note |
| `stickynotes/editing.py` | Note font, bold, italic, letter sizes, for both kinds of window |
| `stickynotes/note_manager.py` | All notes, saving, Undo, the icon next to the clock |
| `stickynotes/panels.py` | How to use, updates, suggestion, About, the floating Undo bar |
| `stickynotes/chrome.py` | The header of the small windows, resize from the edges, keeping a window on a connected screen |
| `stickynotes/theme.py` | The colours and the style sheets. The sister apps use the same values |
| `stickynotes/icons.py` | The small icons, drawn in code |
| `stickynotes/storage.py` | The notes file: safe saving, backup, the one-time copy from the old names |
| `stickynotes/knock.py`, `stickynotes/single_instance.py` | One copy only |
| `stickynotes/update_check.py` | Check for updates |

The note font is JetBrains Mono, packed with the app under the SIL Open Font License (`assets/fonts/OFL.txt`).

## Licence

GPLv3, see [LICENSE](LICENSE). Copyright (C) 2026 John Winsome Munar.

You may read, build, change and share this code. If you pass on or publish a changed version, you must publish your source code under the same licence and keep the copyright notice.

Versions before 2.0.0 were under the MIT licence, and those copies stay under it.

The name Munar Notes and the icon are not covered by the licence. A changed version must use its own name and icon.

Keywords: notes app for Windows, sticky notes Windows, desktop notes, always on top notes, pinned notes, search notes, keyboard shortcuts, fast notes app, notes for students, notes for seafarers, open source notes app, offline notes, no account, Python PySide6.
