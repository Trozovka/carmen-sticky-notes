"""The very first thing a start does: find out if Kantan Notes is already running.

If it is, the running copy is told to show its window and this start leaves.
Nothing of Qt is loaded for that, so a second start is over in a moment.

Two parts, both from Windows itself:
- a named lock, taken by the first copy as soon as it starts. It tells a later
  start that a copy is there, also in the short time before that copy can listen;
- the named pipe of the running copy (see single_instance.py). Opening it is the knock.
"""

import os
import sys
import time


RUNNING_NAME = "KantanNotes.Running"


def server_name(data_path) -> str:
    # One name per notes file, so a test copy and the installed app do not block each other.
    # (The same name as in 2.0.0, so an old copy and a new one never run on the same file.)
    text = str(data_path).lower().encode("utf-8")
    try:
        from _sha1 import sha1  # inside Python itself; hashlib would load the big OpenSSL file first
    except ImportError:
        from hashlib import sha1
    return f"kantan-notes-{sha1(text).hexdigest()[:16]}"


def knock(data_path, wait_s: float = 0.0) -> bool:
    """True if a running copy took the knock. With `wait_s` it keeps trying for
    that long (the other copy may still be starting)."""
    if sys.platform != "win32":
        return False
    pipe = "\\\\.\\pipe\\" + server_name(data_path)
    deadline = time.monotonic() + wait_s
    while True:
        try:
            handle = os.open(pipe, os.O_RDWR | os.O_BINARY)
        except OSError:
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.05)
            continue
        # The running copy takes the connection itself as the knock and hangs up
        # at once, so a failed write or close here means nothing.
        try:
            os.write(handle, b"show")
        except OSError:
            pass
        try:
            os.close(handle)
        except OSError:
            pass
        return True


def let_running_copy_come_forward():
    """Windows lets only the program the user just started bring a window to the
    front. This start hands that right to the running copy."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except Exception:
        pass


class StartLock:
    """Held by a copy from its first moment until it ends. `first` is False when
    another copy already holds it."""

    def __init__(self, data_path):
        self.first = True
        self._handle = None
        if sys.platform != "win32":
            return
        try:
            import ctypes

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CreateMutexW.restype = ctypes.c_void_p
            self._handle = kernel32.CreateMutexW(None, False, "Local\\" + server_name(data_path) + "-start")
            self.first = ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS
            # The same name for every copy: the installer asks for it (AppMutex in
            # installer.iss), so it can tell the user to quit the program first.
            self._running = kernel32.CreateMutexW(None, False, RUNNING_NAME)
        except Exception:
            self.first = True
