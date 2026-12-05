"""Second start must find the first copy. Run on Windows: python tests\\test_single_instance.py
Uses a made-up notes path, so the running app and the user's notes are never touched."""
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QCoreApplication, QTimer  # noqa: E402

from stickynotes.single_instance import InstanceServer, tell_running_copy  # noqa: E402

app = QCoreApplication(sys.argv)
fake = Path(tempfile.gettempdir()) / f"sticky-test-{os.getpid()}" / "notes_data.json"

assert tell_running_copy(fake, 200) is False, "no copy running: nothing answers"

server = InstanceServer(fake)
seen = []
server.show_requested.connect(lambda: seen.append(1))

# The knock blocks while it waits, so it runs in a child process, as a real second start would.
import subprocess  # noqa: E402

code = (
    "import sys;sys.path.insert(0, r'%s');"
    "from PySide6.QtCore import QCoreApplication;a=QCoreApplication([]);"
    "from pathlib import Path;from stickynotes.single_instance import tell_running_copy;"
    "sys.exit(0 if tell_running_copy(Path(r'%s')) else 3)"
) % (Path(__file__).resolve().parent.parent, fake)
child = subprocess.Popen([sys.executable, "-c", code])
result = {}


def poll():
    rc = child.poll()
    if rc is not None:
        result["rc"] = rc
        QTimer.singleShot(200, app.quit)
    else:
        QTimer.singleShot(50, poll)


QTimer.singleShot(50, poll)
QTimer.singleShot(15000, app.quit)
app.exec()
assert result.get("rc") == 0, f"second start did not reach the first copy: {result}"
assert seen, "first copy was not told to show itself"

server.close()
other = Path(tempfile.gettempdir()) / "sticky-test-other" / "notes_data.json"
assert tell_running_copy(other, 200) is False, "a different notes file is a different app copy"
assert tell_running_copy(fake, 200) is False, "after the first copy closes, nothing answers"
print("single instance: 5 checks passed")
