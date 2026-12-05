"""Kantan Notes: notes that stay on your desktop.

Copyright (C) 2026 John Winsome Munar

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, version 3 of the License.

This program is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
FOR A PARTICULAR PURPOSE. See the GNU General Public License in the file
LICENSE for more details.

The name "Kantan Notes" and the icon are not covered by the licence. A changed
version must use its own name and icon.
"""

import sys

from PySide6.QtWidgets import QApplication

from stickynotes import APP_NAME, __version__, icons
from stickynotes.fonts import load_note_fonts
from stickynotes.note_manager import NoteManager
from stickynotes.single_instance import InstanceServer, tell_running_copy
from stickynotes.storage import DATA_FILE


def _own_taskbar_identity():
    """Tells Windows this is Kantan Notes and not "Python", so it shows the app's own icon."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CaptainMunar.KantanNotes")
    except Exception:
        pass


def main():
    _own_taskbar_identity()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setWindowIcon(icons.app_icon())
    load_note_fonts()
    app.setQuitOnLastWindowClosed(False)  # keep running in the tray with 0 notes open

    # One copy only: a second start shows the running copy and leaves.
    if tell_running_copy(DATA_FILE):
        return 0
    instance = InstanceServer(DATA_FILE, app)

    manager = NoteManager(app)
    manager.load_all()
    instance.show_requested.connect(manager.show_from_second_start)
    app.aboutToQuit.connect(instance.close)

    sys.exit(app.exec())


if __name__ == "__main__":
    sys.exit(main() or 0)
