"""One running copy only. A second start tells the first copy to show itself, then leaves.

Two copies would each keep their own notes in memory and write the whole file,
so the last one to save would wipe the other's changes."""

import hashlib

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket


def _server_name(data_path) -> str:
    # One name per notes file, so a test copy and the installed app do not block each other.
    digest = hashlib.sha1(str(data_path).lower().encode("utf-8")).hexdigest()[:16]
    return f"sticky-notes-{digest}"


def tell_running_copy(data_path, timeout_ms: int = 500) -> bool:
    """True if another copy is running and has been told to show itself."""
    sock = QLocalSocket()
    sock.connectToServer(_server_name(data_path))
    if not sock.waitForConnected(timeout_ms):
        return False
    sock.write(b"show")
    sock.flush()
    sock.waitForBytesWritten(timeout_ms)
    sock.disconnectFromServer()
    return True


class InstanceServer(QObject):
    """Held by the first copy. Emits `show_requested` when a later start knocks."""

    show_requested = Signal()

    def __init__(self, data_path, parent=None):
        super().__init__(parent)
        name = _server_name(data_path)
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_connection)
        if not self._server.listen(name):
            # A name left behind by a copy that crashed. Clear it and try once more.
            QLocalServer.removeServer(name)
            self._server.listen(name)

    def _on_connection(self):
        while self._server.hasPendingConnections():
            sock = self._server.nextPendingConnection()
            sock.disconnected.connect(sock.deleteLater)
            sock.disconnectFromServer()
            self.show_requested.emit()

    def close(self):
        self._server.close()
