"""Check for updates: reads one small public file that lists the newest version of each app.

It is asked for only when the user clicks "Check for updates", never on a timer.
The reading is done on a side thread with a time limit, so the window never waits."""

import json
import sys
import threading
import urllib.request

from PySide6.QtCore import QObject, Signal

from . import APP_NAME, __version__

VERSIONS_URL = "https://raw.githubusercontent.com/Trozovka/app-versions/main/versions.json"
VERSIONS_KEY = "carmen-sticky-notes"
# The Linux program asks only for its own entry, so it never points to the
# Windows installer. While the file has no Linux entry there is no newer
# Linux version to tell about.
LINUX = sys.platform.startswith("linux")
LINUX_VERSIONS_KEY = VERSIONS_KEY + "-linux"
TIMEOUT_S = 8

COULD_NOT_CHECK = "Could not check. Try again when online."


def _parse_version(text):
    try:
        return tuple(int(part) for part in str(text).strip().split("."))
    except ValueError:
        return None


def _fetch(timeout=TIMEOUT_S):
    request = urllib.request.Request(VERSIONS_URL, headers={"User-Agent": APP_NAME.replace(" ", "") + "-App"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read(200_000).decode("utf-8"))


def check_for_update(fetch=_fetch, current=__version__, linux=None) -> dict:
    """Returns {"status": "up_to_date" | "update_available" | "error", "latest": str | None, "url": str | None}.
    No internet, a missing entry for this app or an odd answer all give "error"
    (the Linux program without a Linux entry: "up_to_date")."""
    linux = LINUX if linux is None else linux
    try:
        versions = fetch()
        if linux and LINUX_VERSIONS_KEY not in versions:
            return {"status": "up_to_date", "latest": str(current), "url": None}
        entry = versions[LINUX_VERSIONS_KEY if linux else VERSIONS_KEY]
        latest_text = str(entry["version"])
        url = str(entry["url"])
        latest = _parse_version(latest_text)
        if latest is None or not url.startswith("https://"):
            raise ValueError("odd entry")
    except Exception:
        return {"status": "error", "latest": None, "url": None}
    mine = _parse_version(current)
    if mine is not None and latest > mine:
        return {"status": "update_available", "latest": latest_text, "url": url}
    return {"status": "up_to_date", "latest": latest_text, "url": url}


def result_text(result) -> str:
    if result["status"] == "update_available":
        return f"Version {result['latest']} is ready. You have {__version__}."
    if result["status"] == "up_to_date":
        return f"You have the newest version, {__version__}."
    return COULD_NOT_CHECK


class UpdateChecker(QObject):
    """Runs one check away from the window and reports with `finished`."""

    finished = Signal(dict)

    def __init__(self, fetch=_fetch, parent=None):
        super().__init__(parent)
        self._fetch = fetch
        self._thread = None

    def busy(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.busy():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        result = check_for_update(self._fetch)
        try:
            self.finished.emit(result)  # crosses to the window's thread by itself
        except RuntimeError:
            pass  # the app was closed while the check was running
