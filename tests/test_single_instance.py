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

# ----- 2.1.0: the fast knock of a second start, with nothing of Qt loaded -----
from stickynotes import knock  # noqa: E402

assert knock.server_name(fake) == knock.server_name(str(fake).upper()), "the name does not depend on letter case"
fast = (
    "import sys;sys.path.insert(0, r'%s');"
    "from pathlib import Path;from stickynotes import knock;"
    "ok = knock.knock(Path(r'%s'), wait_s=3.0);"
    "sys.exit(4 if 'PySide6' in sys.modules else (0 if ok else 3))"
) % (Path(__file__).resolve().parent.parent, fake)
seen.clear()
result.clear()
child = subprocess.Popen([sys.executable, "-c", fast])
QTimer.singleShot(50, poll)
QTimer.singleShot(15000, app.quit)
app.exec()
if sys.platform == "win32":
    assert result.get("rc") == 0, f"the fast knock did not reach the first copy (4 = it loaded Qt): {result}"
    assert seen, "first copy was not told to show itself by the fast knock"
    seen.clear()
    result.clear()
    child = subprocess.Popen([sys.executable, "-c", fast])
    QTimer.singleShot(50, poll)
    QTimer.singleShot(15000, app.quit)
    app.exec()
    assert result.get("rc") == 0 and seen, "a third start is taken as well"
    assert knock.knock(Path(tempfile.gettempdir()) / "sticky-test-nobody" / "notes_data.json") is False, \
        "no copy running: the fast knock finds nobody, at once"
    first_lock = knock.StartLock(fake)
    second_lock = knock.StartLock(fake)
    assert first_lock.first is True and second_lock.first is False, "the start lock tells the first copy from a later one"
    assert knock.StartLock(Path(tempfile.gettempdir()) / "sticky-test-other" / "notes_data.json").first is True, \
        "another notes file has its own lock"

server.close()
other = Path(tempfile.gettempdir()) / "sticky-test-other" / "notes_data.json"
assert tell_running_copy(other, 200) is False, "a different notes file is a different app copy"
assert tell_running_copy(fake, 200) is False, "after the first copy closes, nothing answers"
if sys.platform == "win32":
    assert knock.knock(fake) is False, "after the first copy closes, the fast knock finds nobody"
print("single instance: 14 checks passed")
