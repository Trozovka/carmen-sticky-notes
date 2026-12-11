"""Carmen Sticky Notes: notes that stay on your desktop.

Copyright (C) 2026 John Winsome Munar

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, version 3 of the License.

This program is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS
FOR A PARTICULAR PURPOSE. See the GNU General Public License in the file
LICENSE for more details.

The name "Carmen Sticky Notes" and the icon are not covered by the licence. A changed
version must use its own name and icon.
"""

import os
import sys
import time

# For tools\startup_time.py only: with this set, the times of the steps of a start are written to that file.
_TIMING_FILE = os.environ.get("CARMEN_STICKY_NOTES_TIMING")


def _mark(step):
    if _TIMING_FILE:
        try:
            with open(_TIMING_FILE, "a", encoding="utf-8") as fh:
                fh.write(f"{time.time():.4f} {step}\n")
        except OSError:
            pass


def _own_taskbar_identity():
    """Tells Windows this is Carmen Sticky Notes and not "Python", so it shows the app's own icon."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CaptainMunar.CarmenStickyNotes")
    except Exception:
        pass


def _qt_plugins():
    """In the installed program: tells Qt where its plugins are (the "windows"
    platform plugin and the .ico reader), the folder PySide6\\plugins of the program."""
    base = getattr(sys, "_MEIPASS", None)
    # Only where that folder is (the Windows program). The Linux program keeps
    # the plugins in PySide6/Qt/plugins and PyInstaller's own start-up script finds them.
    if base and os.path.isdir(os.path.join(base, "PySide6", "plugins")):
        os.environ["QT_PLUGIN_PATH"] = os.path.join(base, "PySide6", "plugins")


def main():
    # First of all, before anything of Qt is loaded: is a copy already running?
    # Then it shows its window and this start is over in a moment.
    _mark("python ready")
    from stickynotes import knock
    from stickynotes.storage import DATA_FILE

    _mark("notes file known")
    lock = knock.StartLock(DATA_FILE)
    knock.let_running_copy_come_forward()
    if knock.knock(DATA_FILE):
        _mark("handed over to the running copy")
        return 0
    if not lock.first and knock.knock(DATA_FILE, wait_s=5.0):
        _mark("handed over to the copy that was still starting")
        return 0
    _mark("no copy running")

    _own_taskbar_identity()
    _qt_plugins()
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QApplication

    from stickynotes import APP_NAME, __version__, icons, theme
    from stickynotes.fonts import load_note_fonts
    from stickynotes.note_manager import NoteManager

    _mark("Qt loaded")
    app = QApplication(sys.argv)
    _mark("QApplication made")
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)  # keep running next to the clock with no window open
    app.setStyle("Fusion")  # the same on every Windows; the colours come from theme.py
    hints = app.styleHints()
    if hasattr(hints, "setColorScheme"):
        hints.setColorScheme(Qt.ColorScheme.Light)  # one look only, also when Windows is set to dark
    theme.set_scale(theme.windows_text_scale())  # the Windows "Text size" setting, read once
    app.setFont(QFont(theme.FONT, theme.TEXT_PT))
    app.setWindowIcon(icons.app_icon())
    load_note_fonts()
    _mark("fonts loaded")

    if sys.platform != "win32":
        from stickynotes.single_instance import tell_running_copy

        if tell_running_copy(DATA_FILE):
            return 0

    manager = NoteManager(app, tray=False)
    manager.load_all()  # the main window is on the screen after this line
    _mark("main window shown")

    def after_first_window():
        """What the first window does not need: listening for a second start,
        the icon next to the clock, the sticky notes of the last run."""
        from stickynotes.single_instance import InstanceServer

        instance = InstanceServer(DATA_FILE, app)
        instance.show_requested.connect(manager.show_from_second_start)
        app.aboutToQuit.connect(instance.close)
        manager.build_tray()
        manager.open_saved_stickies()
        _mark("tray icon, listening, sticky notes")

    QTimer.singleShot(0, after_first_window)
    app.commitDataRequest.connect(lambda *_: manager.session_ending())  # Windows is shutting down or signing out
    app.aboutToQuit.connect(manager.shutdown)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main() or 0)
