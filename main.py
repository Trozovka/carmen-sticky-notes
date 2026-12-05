import sys

from PySide6.QtWidgets import QApplication

from stickynotes.fonts import load_note_fonts
from stickynotes.note_manager import NoteManager
from stickynotes.single_instance import InstanceServer, tell_running_copy
from stickynotes.storage import DATA_FILE


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Simple Sticky Notes")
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
