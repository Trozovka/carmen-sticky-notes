# Carmen Sticky Notes

Sticky notes and a notes list for Windows, with search. Free, open source, offline, no account.

Earlier versions had another name. Your notes come over by themselves: see "If you used an older version" below.

Part of the Carmen tools for land and office work. By John Winsome Munar, Master Mariner. [captainmunar.com](https://captainmunar.com)

Keywords: Carmen Sticky Notes, sticky notes app for Windows, sticky notes Windows 10 and 11, notes app for Windows, desktop notes, always on top notes, pinned notes, search notes, keyboard shortcuts, fast notes app, notes for students, notes for seafarers, open source notes app, offline notes, free notes app, no account, Python PySide6.

<img src="assets/carmen-icon-512.png" width="96" alt="Carmen Sticky Notes icon">

![The main window: the list of notes on the left, the chosen note on the right](docs/carmen-sticky-notes.png)

## For seafarers, students and office use

Questions and ideas: hello@captainmunar.com

### Install it

1. Download `CarmenStickyNotesSetup.exe` from [GitHub Releases](https://github.com/Trozovka/carmen-sticky-notes/releases/latest).
2. Double-click it. If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. Windows shows this because the program is not signed.
3. Setup asks for the folder. Keep the one it shows or choose another one, for example on drive D.
4. Start Carmen Sticky Notes from the Desktop or from the Start menu.

An update is installed the same way, over the old one. Your notes are kept.

The app does not start with Windows. It starts when you start it.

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

### What it does

- In the list the other notes follow the pinned ones, the one changed last first.
- Bold, italic, and letter sizes from 10 to 72.
- Seven paper colours: yellow, green, pink, purple, blue, grey, charcoal.
- It follows the Windows "Text size" setting (Settings, Accessibility): bigger text in Windows gives bigger text and buttons in the app.
- Text, place, size and colour of each note are back the next time you start it.
- It opens fast. Only one copy of the app runs: if you start it again, the running copy shows its window.
- The app goes online only when you click "Check for updates".

### New in 2.4.1

- The window stays above the taskbar, so "Note deleted. Undo" is always in sight.
- Search finds Peña when you type PENA: letters with and without accents count as the same.
- How to use says to quit the program before putting a backup copy back.
- About has a "Support this app" link.

### New in 2.4.0

- New program icon.

### Where the notes are kept

On your computer only, in this file:

`%LOCALAPPDATA%\Carmen Sticky Notes\notes_data.json`

Copy this file if you want a backup. The app also keeps the save before the last one beside it, as `notes_data.json.bak`.

To put a backup copy back, first quit Carmen Sticky Notes: right-click the icon next to the clock, then Quit. Then put the copy in place and start the app again. While it runs, it does not read the file again, and its next save writes over the copy.

The notes are not in the program folder. An update or an uninstall does not touch them.

### If you used an older version

Earlier versions of this program had another name. Your notes are safe in every case below. Nothing is deleted from the old folders.

**From version 2.2.0 (the one with an installer).** In the old program, click the gear, then **Check for updates**, then **Open the download page**, and download `CarmenStickyNotesSetup.exe`. Or get it from GitHub Releases (Install it, step 1). Run it over the old program. Setup asks you to quit the old program first if it is running. Windows keeps one entry for the program, now named Carmen Sticky Notes. Setup may offer a new folder beside the old one, for example `D:\Carmen Sticky Notes`. It removes the old program files and the old shortcuts.

On its first start Carmen Sticky Notes copies your notes and settings from the older version's folder and checks the copy:

```
%LOCALAPPDATA%\Munar Notes\
```

The old folder is not changed. It stays as a backup until you delete it yourself.

**From versions before that.** They were one exe file with no installer. Install Carmen Sticky Notes and start it once. It copies your notes and settings by itself, one time. The old notes file stays where it was, as a backup. Then delete the old exe file and its shortcut.

If you used more than one of the older versions, the notes of all of them are brought together. No note is left behind and no note is there twice.

## For developers

Python 3.12 or newer and PySide6 (Qt). The app must run with a Windows Python, not inside WSL. Staying above other windows is done by Windows itself.

### Run

```
git clone https://github.com/Trozovka/carmen-sticky-notes.git
cd carmen-sticky-notes
pip install -r requirements.txt
python main.py
```

Run from source, the notes are kept in `notes_data.json` beside `main.py`, not in `%LOCALAPPDATA%`.

`create-desktop-shortcut.ps1` puts a "Carmen Sticky Notes" shortcut on the Desktop that starts the app from this folder. `remove-desktop-shortcut.ps1` takes it away.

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
python tools\make_previews.py C:\Users\Public\carmen-sticky-notes-preview
```

### Build

```
.\build-exe.ps1
```

It makes two things:

- `dist\CarmenStickyNotes\CarmenStickyNotes.exe`, the program as a folder (PyInstaller, `CarmenStickyNotes.spec`).
- `installer_output\CarmenStickyNotesSetup.exe`, the installer (Inno Setup 6, `installer.iss`). This is the file to share.

Up to 2.0.0 the program was one big exe. Such a file unpacks itself on every start, and that took seconds. The folder build starts at once. `CarmenStickyNotes.spec` also leaves out the parts of Qt the app does not use.

To measure a start, from the process to the first window, with made-up notes in a temporary folder:

```
python tools\startup_time.py dist\CarmenStickyNotes\CarmenStickyNotes.exe
```

The icon is the Carmen icon, `assets\carmen.ico` and `assets\carmen-icon-512.png`, used as it was given. The "carmen Sticky Notes" pictures of the top bar and of About are in `assets\logo`. They are made by `python tools\make_header.py "path\to\Nunito[wght].ttf"` from the Carmen logo and the Nunito font (needs fonttools, uharfbuzz, cairosvg and Pillow; not needed to run the app). The same tool makes the small installer pictures in `assets\installer`. `python tools\make_chevrons.py` makes the two small arrows of the letter-size list.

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
| `stickynotes/icons.py` | The small icons, drawn in code, the app icon and the "carmen Sticky Notes" picture |
| `stickynotes/storage.py` | The notes file: safe saving, backup, the one-time checked copy from the old names |
| `stickynotes/knock.py`, `stickynotes/single_instance.py` | One copy only |
| `stickynotes/update_check.py` | Check for updates |

The note font is JetBrains Mono, packed with the app under the SIL Open Font License (`assets/fonts/OFL.txt`). The letters of the Carmen logo are Nunito, SIL Open Font License (`assets/logo/NUNITO-OFL.txt`); they are kept as drawn shapes in the pictures, so the font file itself is not shipped.

## Licence

GPLv3, see [LICENSE](LICENSE). Copyright (C) 2026 John Winsome Munar.

You may read, build, change and share this code. If you pass on or publish a changed version, you must publish your source code under the same licence and keep the copyright notice.

Versions before 2.0.0 were under the MIT licence, and those copies stay under it.

The name Carmen Sticky Notes, the Carmen logo and the icon are not covered by the licence. A changed version must use its own name and icon.
