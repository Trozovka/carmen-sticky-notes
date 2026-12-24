"""Window parts shared by the notes and by the other windows of the app:
the header you drag, resizing from the edges, the plain window with its own
header ("Panel"), and keeping a window on a screen that is connected."""

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLabel, QMenu, QToolButton, QVBoxLayout, QWidget

from . import icons, theme

def icon_size(pixels=20) -> QSize:
    """The size of a small icon at the text size in use."""
    side = theme.px(pixels)
    return QSize(side, side)


def styled_menu(parent=None, title=None) -> QMenu:
    """A menu in the colours of the app, with round corners (Windows would
    paint the corners of a plain menu square)."""
    menu = QMenu(title, parent) if title is not None else QMenu(parent)
    menu.setWindowFlag(Qt.FramelessWindowHint, True)
    menu.setWindowFlag(Qt.NoDropShadowWindowHint, True)
    menu.setAttribute(Qt.WA_TranslucentBackground, True)
    menu.setStyleSheet(theme.menu_qss())
    return menu


def place_on_screen(rect: QRect, screens, primary: QRect) -> QPoint:
    """Where a window saved at `rect` should open. If enough of its top strip is
    on one of the connected `screens` it stays where it was. If not (the second
    screen is gone, or the place was saved on another computer), it opens on the
    main screen."""
    grip = QRect(rect.left(), rect.top(), rect.width(), 40)
    for screen in screens:
        seen = grip.intersected(screen)
        if seen.width() >= 60 and seen.height() >= 20:
            return rect.topLeft()
    x = primary.left() + min(60, max(0, primary.width() - rect.width()))
    y = primary.top() + min(60, max(0, primary.height() - rect.height()))
    return QPoint(x, y)


def fit_inside(frame: QRect, area: QRect) -> QRect:
    """`frame` (the whole window, title bar included) moved, and made smaller
    only when it is bigger, so that it lies wholly inside `area`: the free part
    of a screen, without the taskbar."""
    width, height = min(frame.width(), area.width()), min(frame.height(), area.height())
    x = min(max(frame.left(), area.left()), area.left() + area.width() - width)
    y = min(max(frame.top(), area.top()), area.top() + area.height() - height)
    return QRect(x, y, width, height)


def connected_screens():
    return [s.availableGeometry() for s in QGuiApplication.screens()]


def main_screen() -> QRect:
    screen = QGuiApplication.primaryScreen()
    return screen.availableGeometry() if screen is not None else QRect(0, 0, 1280, 720)


class DragHeader(QFrame):
    """The strip at the top of a window: drag it to move the window. It keeps
    its own mouse events, so a drag never reaches what is below it."""

    def __init__(self, window, on_moved=None, parent=None):
        super().__init__(parent)
        self._window = window
        self._on_moved = on_moved
        self._drag_offset = None

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self._window.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.LeftButton:
            self._window.move(event.globalPosition().toPoint() - self._drag_offset)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._drag_offset is not None:
            self._drag_offset = None
            if self._on_moved is not None:
                self._on_moved()
        super().mouseReleaseEvent(event)


class EdgeResizer(QObject):
    """Lets a window without a Windows frame be resized from any edge or corner."""

    def __init__(self, window, margin=6):
        super().__init__(window)
        self._window = window
        self._margin = margin
        window.setMouseTracking(True)
        window.installEventFilter(self)
        for widget in window.findChildren(QWidget):
            # Buttons and the size list handle their own clicks. If the edge test
            # took their edge pixels, they needed two clicks.
            if isinstance(widget, (QToolButton, QComboBox)):
                continue
            widget.setMouseTracking(True)
            widget.installEventFilter(self)

    def _edge_at(self, global_pos):
        geo = self._window.geometry()
        m = self._margin
        horizontal = None
        if global_pos.x() <= geo.left() + m:
            horizontal = Qt.LeftEdge
        elif global_pos.x() >= geo.right() - m:
            horizontal = Qt.RightEdge
        vertical = None
        if global_pos.y() <= geo.top() + m:
            vertical = Qt.TopEdge
        elif global_pos.y() >= geo.bottom() - m:
            vertical = Qt.BottomEdge
        if horizontal and vertical:
            return horizontal | vertical
        return horizontal or vertical

    @staticmethod
    def _cursor_for_edges(edges):
        if not edges:
            return None
        top = bool(edges & Qt.TopEdge)
        bottom = bool(edges & Qt.BottomEdge)
        left = bool(edges & Qt.LeftEdge)
        right = bool(edges & Qt.RightEdge)
        if (top and left) or (bottom and right):
            return Qt.SizeFDiagCursor
        if (top and right) or (bottom and left):
            return Qt.SizeBDiagCursor
        if top or bottom:
            return Qt.SizeVerCursor
        return Qt.SizeHorCursor

    def eventFilter(self, obj, event):
        if event.type() == QEvent.MouseMove:
            cursor = self._cursor_for_edges(self._edge_at(event.globalPosition().toPoint()))
            if cursor is not None:
                obj.setCursor(cursor)
            else:
                obj.unsetCursor()
        elif event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            edges = self._edge_at(event.globalPosition().toPoint())
            if edges:
                handle = self._window.windowHandle()
                if handle is not None and handle.startSystemResize(edges):
                    return True
        return super().eventFilter(obj, event)


class Panel(QFrame):
    """A small window of the app with its own teal header: title on the left,
    close on the right. It takes its colours from theme.py, so it never
    depends on the colours of Windows."""

    closed = Signal()

    def __init__(self, title, on_top=True, resizable=False, auto_size=True):
        """`auto_size`: the window takes the size of what is in it. Off for a
        window with a list or a page that scrolls; that one keeps its own size."""
        super().__init__(None)
        self._auto_size = auto_size
        self.setObjectName("panel")
        self.setWindowTitle(title)
        self.setWindowIcon(icons.app_icon())
        self._on_top = on_top
        self.setWindowFlags(self._flags())

        root = QVBoxLayout(self)
        root.setContentsMargins(1, 1, 1, 1)  # the 1 px line around the window
        root.setSpacing(0)

        self.header = DragHeader(self, parent=self)
        self.header.setObjectName("panelHeader")
        self.header.setFixedHeight(theme.BAR_HEIGHT - 4)
        row = QHBoxLayout(self.header)
        row.setContentsMargins(12, 6, 8, 6)
        row.setSpacing(6)
        self.left_slot = QHBoxLayout()
        self.left_slot.setSpacing(6)
        row.addLayout(self.left_slot)
        self.title_label = QLabel(title, self.header)
        self.title_label.setObjectName("panelTitle")
        row.addSpacing(4)
        row.addWidget(self.title_label)
        row.addStretch(1)
        self.right_slot = QHBoxLayout()
        self.right_slot.setSpacing(6)
        row.addLayout(self.right_slot)
        self.close_btn = self.icon_button("close", "Close")
        self.close_btn.clicked.connect(self.close)
        row.addWidget(self.close_btn)
        root.addWidget(self.header)

        self.body = QVBoxLayout()
        self.body.setContentsMargins(18, 16, 18, 18)
        self.body.setSpacing(10)
        root.addLayout(self.body, 1)

        self._resizer = None
        self._resizable = resizable

    # ---------- building blocks ----------
    def icon_button(self, name, tooltip) -> QToolButton:
        button = QToolButton(self)
        button.setObjectName("iconBtn")
        button.setIconSize(icon_size())
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        button.setCursor(Qt.ArrowCursor)
        button.setIcon(icons.icon(name, theme.LOOK["on_teal"]))
        return button

    def label(self, text, name=None, wrap=True) -> QLabel:
        lbl = QLabel(text, self)
        if name:
            lbl.setObjectName(name)
        lbl.setWordWrap(wrap)
        return lbl

    def rule(self) -> QFrame:
        line = QFrame(self)
        line.setObjectName("rule")
        line.setFixedHeight(1)
        return line

    def finish(self):
        """Call once, after every widget of the window is in place."""
        self.setStyleSheet(theme.panel_qss())
        if self._resizable:
            self._resizer = EdgeResizer(self)

    # ---------- staying on top ----------
    def _flags(self):
        flags = Qt.Tool | Qt.FramelessWindowHint
        if self._on_top:
            flags |= Qt.WindowStaysOnTopHint
        return flags

    def is_on_top(self) -> bool:
        return self._on_top

    def set_on_top(self, on_top: bool):
        if on_top == self._on_top:
            return
        self._on_top = on_top
        was_visible = self.isVisible()
        pos, size = self.pos(), self.size()
        self.setWindowFlags(self._flags())  # changing the flags hides the window
        self.resize(size)
        self.move(pos)
        if was_visible:
            self.show()

    # ---------- showing ----------
    def show_front(self, near=None):
        """Shows the window and brings it to the front. The first time it is put
        over `near` (the main window), always fully on a screen."""
        if not self.isVisible():
            if self._auto_size:
                self.adjustSize()
            area = main_screen()
            if near is not None and near.isVisible():
                screen = QGuiApplication.screenAt(near.geometry().center())
                if screen is not None:
                    area = screen.availableGeometry()
                x = near.x() + max(24, (near.width() - self.width()) // 2)
                y = near.y() + max(48, (near.height() - self.height()) // 3)
            else:
                x = area.center().x() - self.width() // 2
                y = area.center().y() - self.height() // 2
            x = max(area.left() + 8, min(x, area.right() - self.width() - 8))
            y = max(area.top() + 8, min(y, area.bottom() - self.height() - 8))
            self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self.closed.emit()
        super().closeEvent(event)
