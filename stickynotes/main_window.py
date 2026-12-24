"""The main window: teal top bar, the list of notes with the search box on the
left, the chosen note on the right."""

import time

from PySide6.QtCore import QAbstractListModel, QModelIndex, QPoint, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QFont,
    QFontMetrics,
    QGuiApplication,
    QKeySequence,
    QPainter,
    QPen,
    QShortcut,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, icons, notebook, theme
from .chrome import connected_screens, fit_inside, icon_size, main_screen, place_on_screen, styled_menu
from .editing import (
    DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SIZE,
    FONT_SIZES,
    FONT_VERSION,
    NoteFormatting,
    show_note_text_bigger,
)
from .palette import COLOR_NAMES, DEFAULT_COLOR, PALETTE

# Sizes at the normal Windows text size. With bigger text they grow by the same
# factor (theme.px), so the functions below give the sizes in use.
MIN_SIZE = QSize(640, 420)
DEFAULT_SIZE = QSize(1040, 680)
DEFAULT_LIST_WIDTH = 340
MIN_LIST_WIDTH = 260
MIN_NOTE_WIDTH = 380
COMPACT_BELOW = 590  # a narrower note side shows the right-hand buttons as icons only
FOUND_PAPER = "#FFB74D"  # behind a word the search found
FOUND_INK = "#1F2A30"


def min_size() -> QSize:
    return QSize(theme.px(MIN_SIZE.width()), theme.px(MIN_SIZE.height()))


def default_size() -> QSize:
    return QSize(theme.px(DEFAULT_SIZE.width()), theme.px(DEFAULT_SIZE.height()))

MENU_ITEMS = (
    ("how_to", "How to use"),
    ("new_colour", "Colour of new notes"),
    ("updates", "Check for updates"),
    ("suggest", "Suggest an improvement"),
    ("about", "About"),
)


# ---------- the list ----------
class NoteListModel(QAbstractListModel):
    """The rows now shown. Each row is a small dict made by MainWindow."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows = []

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self.rows):
            return None
        row = self.rows[index.row()]
        if role in (Qt.DisplayRole, Qt.AccessibleTextRole):
            return row["title"]
        if role == Qt.ToolTipRole:
            return row["changed"]
        return None

    def set_rows(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()

    def row_of(self, note_id):
        for i, row in enumerate(self.rows):
            if row["id"] == note_id:
                return i
        return -1

    def id_at(self, row):
        return self.rows[row]["id"] if 0 <= row < len(self.rows) else None


class NoteRowDelegate(QStyledItemDelegate):
    """Draws one row: a strip in the paper colour, the title, the time, the first words."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.title_font = QFont(theme.FONT, theme.TEXT_PT)
        self.title_font.setWeight(QFont.DemiBold)
        self.text_font = QFont(theme.FONT, theme.TEXT_PT)
        self._title_h = QFontMetrics(self.title_font).height()
        self._text_h = QFontMetrics(self.text_font).height()
        self._pad = theme.px(9)

    def sizeHint(self, option, index):
        return QSize(200, self._pad + self._title_h + 2 + self._text_h + self._pad + 6)

    def paint(self, painter, option, index):
        row = index.model().rows[index.row()]
        t = theme.LOOK
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        card = QRectF(option.rect).adjusted(8.5, 3.5, -8.5, -2.5)
        chosen = bool(option.state & QStyle.State_Selected)
        under_mouse = bool(option.state & QStyle.State_MouseOver)
        painter.setPen(QPen(QColor(t["teal"] if chosen else t["line"]), 1))
        painter.setBrush(QColor(t["teal_soft"] if chosen else t["hover"] if under_mouse else t["surface"]))
        painter.drawRoundedRect(card, theme.RADIUS, theme.RADIUS)

        colors = PALETTE.get(row["color"], PALETTE[DEFAULT_COLOR])
        painter.setPen(QPen(QColor(t["muted"]), 0.6))
        painter.setBrush(QColor(colors["header"]))
        painter.drawRoundedRect(QRectF(card.left() + 7, card.top() + 8, 7, card.height() - 16), 3, 3)

        left = int(card.left()) + 24
        right = int(card.right()) - 10
        top = int(card.top()) + self._pad - 1

        painter.setFont(self.text_font)
        painter.setPen(QColor(t["muted"]))
        when = row["when"]
        when_w = painter.fontMetrics().horizontalAdvance(when) if when else 0
        painter.drawText(QRect(right - when_w, top, when_w, self._title_h), Qt.AlignRight | Qt.AlignVCenter, when)

        painter.setFont(self.title_font)
        painter.setPen(QColor(t["muted"] if row["empty"] else t["text"]))
        title_w = max(10, right - when_w - 10 - left)
        painter.drawText(QRect(left, top, title_w, self._title_h), Qt.AlignLeft | Qt.AlignVCenter,
                         painter.fontMetrics().elidedText(row["title"], Qt.ElideRight, title_w))

        second = top + self._title_h + 2
        mark_right = right
        for wanted, name in ((row["pinned"], "pin_on"), (row["sticky"], "sticky")):
            if wanted:
                size = min(theme.px(18), self._text_h)
                icons.icon(name, t["teal"]).paint(
                    painter, QRect(mark_right - size, second + (self._text_h - size) // 2, size, size))
                mark_right -= size + 6
        painter.setFont(self.text_font)
        painter.setPen(QColor(t["muted"]))
        snippet_w = max(10, mark_right - left)
        painter.drawText(QRect(left, second, snippet_w, self._text_h), Qt.AlignLeft | Qt.AlignVCenter,
                         painter.fontMetrics().elidedText(row["snippet"], Qt.ElideRight, snippet_w))
        painter.restore()


class NoteList(QListView):
    delete_pressed = Signal()
    enter_pressed = Signal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete:
            self.delete_pressed.emit()
            return
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.enter_pressed.emit()
            return
        super().keyPressEvent(event)


class SearchBox(QLineEdit):
    down_pressed = Signal()
    enter_pressed = Signal()
    escape_pressed = Signal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Down:
            self.down_pressed.emit()
            return
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.enter_pressed.emit()
            return
        if event.key() == Qt.Key_Escape:
            self.escape_pressed.emit()
            return
        super().keyPressEvent(event)


# ---------- the note on the right ----------
class NoteEditor(QWidget, NoteFormatting):
    """The chosen note: the tools on top, the paper, and the line with "Changed" and "Saved"."""

    changed = Signal()  # something to save
    look_changed = Signal()  # pin or colour: the list must show it at once
    sticky_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("editorPane")
        self.note_id = None
        self._data = {}
        self._loading = False
        self._html = ""
        self._text = ""
        self._html_dirty = False
        self._updated_at = 0.0
        self._color_key = DEFAULT_COLOR
        self._pinned = False
        self._preferred_font_size = DEFAULT_FONT_SIZE
        self._compact = None
        self._marked = ()  # the words of the search, marked in the note
        self._build()
        self.body.textChanged.connect(self._on_text_changed)
        self.body.cursorPositionChanged.connect(self._sync_toolbar_to_cursor)
        self._add_format_keys()

    # ---------- parts ----------
    def _tool(self, text="", icon_name=None, tooltip="", checkable=False):
        button = QToolButton(self.tools)
        button.setObjectName("toolBtn")
        button.setText(text)
        if icon_name:
            button.setIcon(icons.icon(icon_name, theme.LOOK["text"]))
            button.setIconSize(icon_size())
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip or text)
        button.setCheckable(checkable)
        button.setFocusPolicy(Qt.TabFocus)
        button.setMinimumHeight(theme.px(36))
        return button

    def _build(self):
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)

        self.tools = QFrame(self)
        self.tools.setObjectName("editorTools")
        row = QHBoxLayout(self.tools)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(6)

        self.bold_btn = self._tool("B", tooltip="Bold (Ctrl+B)", checkable=True)
        bold = QFont(theme.FONT, theme.TEXT_PT)
        bold.setBold(True)
        self.bold_btn.setFont(bold)
        self.bold_btn.setFixedWidth(theme.px(38))
        self.bold_btn.clicked.connect(self._toggle_bold)
        row.addWidget(self.bold_btn)

        self.italic_btn = self._tool("I", tooltip="Italic (Ctrl+I)", checkable=True)
        italic = QFont(theme.FONT, theme.TEXT_PT)
        italic.setItalic(True)
        self.italic_btn.setFont(italic)
        self.italic_btn.setFixedWidth(theme.px(38))
        self.italic_btn.clicked.connect(self._toggle_italic)
        row.addWidget(self.italic_btn)

        self.size_combo = QComboBox(self.tools)
        self.size_combo.setObjectName("sizeBox")
        self.size_combo.setToolTip("Letter size")
        self.size_combo.setAccessibleName("Letter size")
        for size in FONT_SIZES:
            self.size_combo.addItem(str(size), size)
        self.size_combo.setFixedWidth(theme.px(78))
        self.size_combo.setMinimumHeight(theme.px(36))
        self.size_combo.setFocusPolicy(Qt.TabFocus)
        self.size_combo.currentIndexChanged.connect(self._apply_font_size)
        row.addWidget(self.size_combo)

        self.color_btn = self._tool(icon_name="colours", tooltip="Colour of this note")
        self.color_btn.clicked.connect(self._show_color_menu)
        row.addWidget(self.color_btn)

        row.addStretch(1)

        self.pin_btn = self._tool("Pin", "pin_off", checkable=True)
        self.pin_btn.clicked.connect(self._toggle_pin)
        row.addWidget(self.pin_btn)

        self.sticky_btn = self._tool(
            "Sticky note", "sticky",
            "Open this note as a sticky note, a small window of its own (Ctrl+O)")
        self.sticky_btn.clicked.connect(lambda: self.note_id and self.sticky_requested.emit(self.note_id))
        row.addWidget(self.sticky_btn)

        self.delete_btn = self._tool("Delete", "bin", "Delete this note. Undo brings it back.")
        self.delete_btn.clicked.connect(lambda: self.note_id and self.delete_requested.emit(self.note_id))
        row.addWidget(self.delete_btn)
        column.addWidget(self.tools)

        self.body = QTextEdit(self)
        self.body.setObjectName("paper")
        self.body.setFrameShape(QFrame.NoFrame)
        self.body.setAcceptRichText(True)
        self.body.setFont(QFont(DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE))
        self.body.document().setDocumentMargin(18)
        show_note_text_bigger(self.body)
        column.addWidget(self.body, 1)

        self.status_row = QFrame(self)
        self.status_row.setObjectName("statusRow")
        status = QHBoxLayout(self.status_row)
        status.setContentsMargins(16, 5, 16, 6)
        self.changed_label = QLabel("", self.status_row)
        self.changed_label.setObjectName("muted")
        status.addWidget(self.changed_label)
        status.addStretch(1)
        self.saved_label = QLabel("", self.status_row)
        self.saved_label.setObjectName("muted")
        status.addWidget(self.saved_label)
        column.addWidget(self.status_row)
        self._set_compact(False)

    def _set_compact(self, compact):
        if compact == self._compact:
            return
        self._compact = compact
        style = Qt.ToolButtonIconOnly if compact else Qt.ToolButtonTextBesideIcon
        for button in (self.pin_btn, self.sticky_btn, self.delete_btn):
            button.setToolButtonStyle(style)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._set_compact(self.width() < theme.px(COMPACT_BELOW))

    # ---------- one note in, one note out ----------
    def load(self, data):
        """Shows this note. Nothing counts as a change until the user types."""
        self._loading = True
        self._data = dict(data)
        self.note_id = data.get("id")
        self._color_key = data.get("color", DEFAULT_COLOR)
        self._preferred_font_size = data.get("font_size", DEFAULT_FONT_SIZE)
        self._pinned = bool(data.get("pinned", False))
        self._updated_at = data.get("updated_at") or time.time()
        if data.get("html"):
            self.body.setHtml(data["html"])
        else:
            self.body.clear()
        self.body.document().setDocumentMargin(18)
        self._use_note_font(first_time=data.get("font_v") != FONT_VERSION)
        self._select_font_size(self._preferred_font_size)
        self._html = self.body.toHtml()
        self._text = self.body.toPlainText()
        self._html_dirty = False
        self.body.document().clearUndoRedoStacks()
        self._apply_color(self._color_key)
        self._show_pin()
        self._show_changed()
        self.saved_label.setText("")
        self._loading = False
        self.mark_words(self._marked)

    def clear(self):
        self._loading = True
        self.note_id = None
        self._data = {}
        self.body.setExtraSelections([])
        self.body.clear()
        self._html = ""
        self._text = ""
        self._html_dirty = False
        self._loading = False

    def to_dict(self):
        """The note as it is saved. "Last changed" moves only when the text or the colour really changed."""
        if self._html_dirty:
            html = self.body.toHtml()
            if html != self._html:
                self._html = html
                self._text = self.body.toPlainText()
                self._updated_at = time.time()
            self._html_dirty = False
        data = dict(self._data)
        data.update({
            "id": self.note_id,
            "html": self._html,
            "text": self._text,
            "color": self._color_key,
            "font_size": self._preferred_font_size,
            "font_v": FONT_VERSION,
            "updated_at": self._updated_at,
            "pinned": self._pinned,
            "sticky": False,
        })
        return data

    # ---------- words the search found ----------
    def mark_words(self, words):
        """Marks every place where one of `words` stands in the note. The marks are
        only drawn over the text; they are no part of the note and are never saved."""
        self._marked = tuple(word for word in words if word)
        marks = []
        if self.note_id is not None and self._marked:
            document = self.body.document()
            plain = document.toPlainText()

            def qt_place(i):  # Qt counts a letter outside the basic set (an emoji) as two
                return len(plain[:i].encode("utf-16-le")) // 2
            for word in self._marked:
                for start, end in notebook.find_places(plain, word)[:2000 - len(marks)]:
                    cursor = QTextCursor(document)
                    cursor.setPosition(qt_place(start))
                    cursor.setPosition(qt_place(end), QTextCursor.KeepAnchor)
                    mark = QTextEdit.ExtraSelection()
                    mark.cursor = cursor
                    mark.format.setBackground(QColor(FOUND_PAPER))
                    mark.format.setForeground(QColor(FOUND_INK))
                    marks.append(mark)
        self.body.setExtraSelections(marks)

    def marked_count(self):
        return len(self.body.extraSelections())

    # ---------- saving ----------
    def request_save(self):
        if not self._loading and self.note_id is not None:
            self.changed.emit()

    def _on_text_changed(self):
        if self._loading or self.note_id is None:
            return
        self._html_dirty = True
        self.saved_label.setText("")
        self.changed.emit()

    def show_saved(self, ok=True):
        if not ok:
            self.saved_label.setText("Not saved yet. Trying again.")
        elif self.note_id is not None:
            self.saved_label.setText("Saved")
            self._show_changed()
        else:
            self.saved_label.setText("")

    def _show_changed(self):
        self.changed_label.setText(notebook.changed_text(self._updated_at))

    # ---------- pin (top of the list) ----------
    def _show_pin(self):
        on = self._pinned
        self.pin_btn.setChecked(on)
        self.pin_btn.setText("Pinned" if on else "Pin")
        self.pin_btn.setIcon(icons.icon("pin_on", theme.LOOK["on_teal"]) if on
                             else icons.icon("pin_off", theme.LOOK["text"]))
        self.pin_btn.setToolTip(
            "Pinned: this note stays at the top of the list. Click to unpin (Ctrl+P)." if on
            else "Pin: keep this note at the top of the list (Ctrl+P)")

    def _toggle_pin(self):
        if self.note_id is None:
            return
        self._pinned = self.pin_btn.isChecked()
        self._show_pin()
        self.changed.emit()
        self.look_changed.emit()

    def toggle_pin(self):
        if self.note_id is not None:
            self.pin_btn.click()

    def set_pinned(self, on):
        self._pinned = bool(on)
        self._show_pin()

    # ---------- colour ----------
    def color_menu(self):
        menu = styled_menu(self)
        for key in PALETTE:
            action = QAction(icons.swatch(PALETTE[key]["body"], theme.LOOK["muted"]), COLOR_NAMES[key], menu)
            action.triggered.connect(lambda checked=False, k=key: self._apply_color(k, persist=True))
            menu.addAction(action)
        return menu

    def _show_color_menu(self):
        self.color_menu().exec(self.color_btn.mapToGlobal(self.color_btn.rect().bottomLeft() + QPoint(0, 4)))

    def _apply_color(self, key, persist=False):
        changed = persist and key != self._color_key
        if changed:
            self._updated_at = time.time()  # a new colour is a real change
        self._color_key = key
        colors = PALETTE.get(key, PALETTE[DEFAULT_COLOR])
        self.body.setStyleSheet(
            f"QTextEdit#paper {{ background: {colors['body']}; color: {colors['text']}; border: none;"
            f" selection-background-color: {theme.LOOK['teal']}; selection-color: {theme.LOOK['on_teal']}; }}"
        )
        if persist and self.note_id is not None:
            self._show_changed()
            self.changed.emit()
            self.look_changed.emit()


class _MessagePage(QWidget):
    """Shown in place of the note when there is nothing to write in: one line and up to two buttons."""

    def __init__(self, parent=None):
        super().__init__(parent)
        column = QVBoxLayout(self)
        column.setContentsMargins(40, 40, 40, 40)
        column.addStretch(1)
        self.label = QLabel("", self)
        self.label.setObjectName("heading")
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setWordWrap(True)
        column.addWidget(self.label)
        column.addSpacing(14)
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addStretch(1)
        self.first_btn = QPushButton("", self)
        self.first_btn.setObjectName("primary")
        row.addWidget(self.first_btn)
        self.second_btn = QPushButton("", self)
        row.addWidget(self.second_btn)
        row.addStretch(1)
        column.addLayout(row)
        column.addStretch(2)
        self._first = None
        self._second = None
        self.first_btn.clicked.connect(lambda: self._first and self._first())
        self.second_btn.clicked.connect(lambda: self._second and self._second())

    def show_message(self, text, first=None, second=None):
        """`first`, `second`: (button text, what it does) or None."""
        self.label.setText(text)
        for button, spec, name in ((self.first_btn, first, "_first"), (self.second_btn, second, "_second")):
            button.setVisible(spec is not None)
            if spec is not None:
                button.setText(spec[0])
            setattr(self, name, spec[1] if spec is not None else None)


# ---------- the window ----------
class MainWindow(QWidget):
    def __init__(self, manager):
        super().__init__(None)
        self.m = manager
        self.setObjectName("mainWindow")
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(icons.app_icon())
        self.setMinimumSize(min_size())
        self.setStyleSheet(theme.window_qss(icons.asset_url("chevron-dark.png")))

        self._current_id = None
        self._shown_key = None
        self._syncing = False
        self._normal = None  # place and size when not maximised: (x, y, width, height)
        self._want_maximized = False
        self._shown_once = False
        self._after_delete = None  # the note to show when the chosen one is deleted

        self._build()
        self._add_keys()

        self._state_timer = QTimer(self)
        self._state_timer.setSingleShot(True)
        self._state_timer.setInterval(400)
        self._state_timer.timeout.connect(self._keep_state)

        # A screen added, taken away or changed (resolution, taskbar): the
        # window is put back inside the free part of its screen.
        self._screen_timer = QTimer(self)
        self._screen_timer.setSingleShot(True)
        self._screen_timer.setInterval(300)
        self._screen_timer.timeout.connect(self.keep_on_screen)
        gui = QGuiApplication.instance()
        if gui is not None:
            gui.screenAdded.connect(self._watch_screen)
            gui.screenRemoved.connect(self._screens_changed)
            for screen in gui.screens():
                self._watch_screen(screen)

    def _watch_screen(self, screen):
        screen.availableGeometryChanged.connect(self._screens_changed)
        self._screens_changed()

    def _screens_changed(self, *_args):
        self._screen_timer.start()

    def keep_on_screen(self):
        """Keeps the whole window, its lower edge too, inside the free part of the
        screen it is on (not under the taskbar). A maximised window is left alone."""
        special = self.windowState() & (Qt.WindowMaximized | Qt.WindowMinimized | Qt.WindowFullScreen)
        if not self.isVisible() or special:
            return
        frame = self.frameGeometry()
        screen = QGuiApplication.screenAt(frame.center()) or QGuiApplication.screenAt(frame.topLeft())
        area = screen.availableGeometry() if screen is not None else main_screen()
        fitted = fit_inside(frame, area)
        if fitted == frame:
            return
        if fitted.size() != frame.size():
            self.setMinimumSize(min(self.minimumWidth(), self.width() - frame.width() + fitted.width()),
                                min(self.minimumHeight(), self.height() - frame.height() + fitted.height()))
            self.resize(self.width() - frame.width() + fitted.width(), self.height() - frame.height() + fitted.height())
        self.move(fitted.topLeft())

    # ---------- parts ----------
    def _build(self):
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)

        self.top_bar = QFrame(self)
        self.top_bar.setObjectName("topBar")
        self.top_bar.setFixedHeight(theme.BAR_HEIGHT)
        bar = QHBoxLayout(self.top_bar)
        bar.setContentsMargins(20, 0, 8, 0)
        bar.setSpacing(12)
        self.brand = QLabel(self.top_bar)
        self.brand.setObjectName("brand")
        self.brand.setPixmap(icons.header_pixmap("teal", theme.px(icons.HEADER_HEIGHT), self.devicePixelRatioF()))
        self.brand.setAccessibleName(APP_NAME)
        if self.brand.pixmap().isNull():
            self.brand.setText(APP_NAME)  # the picture files are missing: the name in words
        bar.addWidget(self.brand)
        bar.addStretch(1)
        self.settings_btn = QToolButton(self.top_bar)
        self.settings_btn.setObjectName("barBtn")
        self.settings_btn.setFixedSize(theme.px(40), theme.px(40))
        self.settings_btn.setIcon(icons.icon("gear", theme.LOOK["on_teal"]))
        self.settings_btn.setIconSize(icon_size(24))
        self.settings_btn.setToolTip("Settings")
        self.settings_btn.setAccessibleName("Settings")
        self.settings_btn.clicked.connect(self._show_settings_menu)
        bar.addWidget(self.settings_btn)
        column.addWidget(self.top_bar)
        self.settings_menu = None  # made when the gear is first clicked
        self.menu_actions = {}

        self.splitter = QSplitter(Qt.Horizontal, self)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.setHandleWidth(1)
        column.addWidget(self.splitter, 1)

        # left: search, new note, the list
        self.list_pane = QFrame(self.splitter)
        self.list_pane.setObjectName("listPane")
        screen_width = main_screen().width()  # with very big text on a small screen the two sides give way
        self.list_pane.setMinimumWidth(min(theme.px(MIN_LIST_WIDTH), screen_width * 35 // 100))
        left = QVBoxLayout(self.list_pane)
        left.setContentsMargins(0, 10, 0, 8)
        left.setSpacing(8)
        top = QHBoxLayout()
        top.setContentsMargins(10, 0, 10, 0)
        top.setSpacing(8)
        self.search = SearchBox(self.list_pane)
        self.search.setPlaceholderText("Search")
        self.search.setAccessibleName("Search the notes")
        self.search.setToolTip("Search titles and text (Ctrl+F)")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(icons.icon("search", theme.LOOK["muted"]), QLineEdit.LeadingPosition)
        self.search.setMinimumHeight(theme.px(38))
        self.search.textChanged.connect(self._on_search_changed)
        self.search.down_pressed.connect(self._search_down)
        self.search.enter_pressed.connect(self._search_enter)
        self.search.escape_pressed.connect(self._leave_search)
        top.addWidget(self.search, 1)
        self.new_btn = QToolButton(self.list_pane)
        self.new_btn.setObjectName("newBtn")
        self.new_btn.setText("New note")
        self.new_btn.setIcon(icons.icon("plus", theme.LOOK["on_teal"]))
        self.new_btn.setIconSize(icon_size(18))
        self.new_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.new_btn.setToolTip("New note (Ctrl+N)")
        self.new_btn.setMinimumHeight(theme.px(38))
        self.new_btn.clicked.connect(self.new_note)
        top.addWidget(self.new_btn)
        left.addLayout(top)

        self.empty_label = QLabel("", self.list_pane)
        self.empty_label.setObjectName("muted")
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setWordWrap(True)
        self.empty_label.setContentsMargins(16, 16, 16, 16)
        self.empty_label.hide()
        left.addWidget(self.empty_label)

        self.model = NoteListModel(self)
        self.list = NoteList(self.list_pane)
        self.list.setObjectName("noteList")
        self.list.setModel(self.model)
        self.list.setItemDelegate(NoteRowDelegate(self.list))
        self.list.setUniformItemSizes(True)
        self.list.setMouseTracking(True)
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setFrameShape(QFrame.NoFrame)
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._show_row_menu)
        self.list.selectionModel().currentChanged.connect(self._on_row_chosen)
        self.list.doubleClicked.connect(lambda index: self.pop_out(self.model.id_at(index.row())))
        self.list.delete_pressed.connect(self.delete_current)
        self.list.enter_pressed.connect(self.focus_note)
        left.addWidget(self.list, 1)

        self.undo_strip = QFrame(self.list_pane)
        self.undo_strip.setObjectName("undoStrip")
        strip = QHBoxLayout(self.undo_strip)
        strip.setContentsMargins(14, 6, 6, 6)
        self.undo_label = QLabel("Note deleted.", self.undo_strip)
        strip.addWidget(self.undo_label)
        strip.addStretch(1)
        self.undo_btn = QPushButton("Undo", self.undo_strip)
        self.undo_btn.setCursor(Qt.PointingHandCursor)
        self.undo_btn.setToolTip("Bring the note back (Ctrl+Z in the list)")
        self.undo_btn.clicked.connect(self.m.undo_delete)
        strip.addWidget(self.undo_btn)
        strip_row = QHBoxLayout()
        strip_row.setContentsMargins(10, 0, 10, 0)
        strip_row.addWidget(self.undo_strip)
        left.addLayout(strip_row)
        self.undo_strip.hide()

        # right: the note, or one line saying why there is none
        self.stack = QStackedWidget(self.splitter)
        self.stack.setObjectName("editorPane")
        self.stack.setMinimumWidth(min(theme.px(MIN_NOTE_WIDTH), screen_width // 2))
        self.editor = NoteEditor(self.stack)
        self.editor.look_changed.connect(self._on_look_changed)
        self.editor.sticky_requested.connect(self.pop_out)
        self.editor.delete_requested.connect(self._delete_from_tools)
        self.stack.addWidget(self.editor)
        self.message = _MessagePage(self.stack)
        self.stack.addWidget(self.message)

        self.splitter.addWidget(self.list_pane)
        self.splitter.addWidget(self.stack)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.splitterMoved.connect(lambda *_: self._state_changed())

    def _add_keys(self):
        for keys, what in (
            ("Ctrl+N", self.new_note),
            ("Ctrl+F", self.focus_search),
            ("Ctrl+W", self.close),
            ("Ctrl+Tab", self.next_note),
            ("Ctrl+Shift+Tab", self.previous_note),
            ("Ctrl+P", self.toggle_pin),
            ("Ctrl+O", lambda: self.pop_out(self._current_id)),
            ("F1", self.m.show_how_to),
            ("Esc", self._leave_search),
        ):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.setContext(Qt.WindowShortcut)
            shortcut.activated.connect(what)
        undo = QShortcut(QKeySequence("Ctrl+Z"), self.list)
        undo.setContext(Qt.WidgetShortcut)
        undo.activated.connect(self.m.undo_delete)

    # ---------- settings menu ----------
    def _make_settings_menu(self):
        menu = styled_menu(self)
        actions = {
            "how_to": self.m.show_how_to,
            "updates": self.m.show_updates,
            "suggest": self.m.show_suggest,
            "about": self.m.show_about,
        }
        for key, text in MENU_ITEMS:
            if key == "new_colour":
                sub = styled_menu(menu, text)
                menu.addMenu(sub)
                self.colour_menu = sub
                self.colour_actions = {}
                group = QActionGroup(sub)
                for colour in PALETTE:
                    action = QAction(icons.swatch(PALETTE[colour]["body"], theme.LOOK["muted"]), "", sub)
                    action.setCheckable(True)
                    action.triggered.connect(lambda checked=False, c=colour: self._set_new_colour(c))
                    group.addAction(action)
                    sub.addAction(action)
                    self.colour_actions[colour] = action
                self.menu_actions[key] = sub.menuAction()
                continue
            action = QAction(text, menu)
            action.triggered.connect(actions[key])
            menu.addAction(action)
            self.menu_actions[key] = action
        self.settings_menu = menu
        self._show_new_colour()
        return menu

    def _show_new_colour(self):
        now = self.m.settings.get("default_color", DEFAULT_COLOR)
        for colour, action in self.colour_actions.items():
            chosen = colour == now
            action.setChecked(chosen)
            action.setText(COLOR_NAMES[colour] + ("  (chosen)" if chosen else ""))

    def _set_new_colour(self, colour):
        self.m.set_setting("default_color", colour)
        self._show_new_colour()

    def _show_settings_menu(self):
        """Opens the menu under the gear, its right edge in line with the gear."""
        menu = self.settings_menu or self._make_settings_menu()
        self._show_new_colour()
        menu.ensurePolished()
        corner = self.settings_btn.mapToGlobal(self.settings_btn.rect().bottomRight())
        menu.popup(QPoint(corner.x() - menu.sizeHint().width() + 1, corner.y() + 4))

    # ---------- the rows ----------
    @staticmethod
    def _key(notes, stickies):
        return [(n.get("id"), n.get("updated_at"), n.get("color"), bool(n.get("pinned")), n.get("id") in stickies)
                for n in notes]

    def _visible(self):
        return notebook.visible_notes(self.m.all_notes.values(), self.search.text())

    def refresh(self):
        """Draws the list again: the search, pinned notes first, then the note changed last."""
        notes = self._visible()
        stickies = self.m.sticky_ids()
        self._shown_key = self._key(notes, stickies)
        now = time.time()
        rows = []
        for note in notes:
            title, snippet = notebook.title_and_snippet(notebook.note_text(note))
            rows.append({
                "id": note.get("id"),
                "title": title,
                "snippet": snippet,
                "empty": title == notebook.EMPTY_TITLE,
                "when": notebook.when_text(note.get("updated_at"), now),
                "changed": notebook.changed_text(note.get("updated_at")),
                "color": note.get("color", DEFAULT_COLOR),
                "pinned": bool(note.get("pinned")),
                "sticky": note.get("id") in stickies,
            })
        self._syncing = True
        self.model.set_rows(rows)
        self._syncing = False
        if not rows:
            self.empty_label.setText("No note has these words." if self.search.text().strip() else "No notes yet.")
        self.empty_label.setVisible(not rows)
        if self._current_id not in self.m.all_notes:
            if self._after_delete in self.m.all_notes:
                self._current_id = self._after_delete
            else:
                self._current_id = rows[0]["id"] if rows else None
            self._show_current()
            if self._current_id is not None:
                self.m.note_chosen(self._current_id)
        self._mark_row(self._current_id)

    def refresh_if_changed(self):
        """Draws the rows again only when a note was added, deleted or really changed."""
        if self._key(self._visible(), self.m.sticky_ids()) != self._shown_key:
            self.refresh()

    def _mark_row(self, note_id):
        row = self.model.row_of(note_id)
        self._syncing = True
        if row >= 0:
            self.list.setCurrentIndex(self.model.index(row, 0))
        else:
            self.list.clearSelection()
            self.list.setCurrentIndex(QModelIndex())
        self._syncing = False

    def _on_row_chosen(self, current, _previous):
        if self._syncing or not current.isValid():
            return
        self.select(self.model.id_at(current.row()))

    def _on_look_changed(self):
        self.m.flush()
        self.refresh()

    # ---------- which note is shown ----------
    def current_id(self):
        return self._current_id

    def select(self, note_id, focus=False):
        """Shows this note on the right. The note shown before keeps its last letters."""
        if note_id is None or note_id not in self.m.all_notes:
            return
        if note_id != self._current_id or self.editor.note_id != note_id:
            self.m.flush()
            self._current_id = note_id
            self._show_current()
            self.m.note_chosen(note_id)
        self._mark_row(note_id)
        if focus:
            self.focus_note()

    def _show_current(self):
        note_id = self._current_id
        if note_id is None or note_id not in self.m.all_notes:
            self.m.editor_left()
            self.editor.clear()
            self.message.show_message("No notes yet.", ("New note", self.new_note))
            self.stack.setCurrentWidget(self.message)
        elif self.m.is_sticky(note_id):
            self.m.editor_left()
            self.editor.clear()
            self.message.show_message(
                "This note is open as a sticky note.",
                ("Show it", lambda: self.m.open_note(note_id)),
                ("Bring it back here", lambda: self.m.dock(note_id)),
            )
            self.stack.setCurrentWidget(self.message)
        else:
            self.m.editor_left()
            self.editor.load(self.m.all_notes[note_id])
            # As for a sticky note: the note as it is now shown is the saved copy
            # (an old note is moved to the note font here, once).
            self.m.all_notes[note_id] = self.editor.to_dict()
            self.stack.setCurrentWidget(self.editor)

    def show_note_again(self, note_id):
        """A note went out as a sticky note or came back: show what is true now."""
        if note_id == self._current_id:
            self._show_current()
        self.refresh()

    # ---------- what the keys and buttons do ----------
    def new_note(self):
        if self.search.text():
            self.search.clear()  # or the new, empty note would not be in the list
        note_id = self.m.create_note()
        self.refresh()
        self.select(note_id, focus=True)

    def focus_note(self):
        if self.stack.currentWidget() is self.editor and self.editor.note_id is not None:
            self.editor.body.setFocus()

    def focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def _on_search_changed(self, text):
        self.m.flush()  # letters typed a moment ago are searched too
        self.refresh()
        self.editor.mark_words(text.split())

    def _search_down(self):
        if self.model.rows:
            self.list.setFocus()
            if not self.list.currentIndex().isValid():
                self.select(self.model.id_at(0))

    def _search_enter(self):
        if self.model.rows:
            row = self.list.currentIndex().row() if self.list.currentIndex().isValid() else 0
            self.select(self.model.id_at(row), focus=True)

    def _leave_search(self):
        if self.search.text():
            self.search.clear()
        else:
            self.focus_note()

    def _step(self, by):
        count = len(self.model.rows)
        if not count:
            return
        row = self.model.row_of(self._current_id)
        row = (row + by) % count if row >= 0 else 0
        self.select(self.model.id_at(row))

    def next_note(self):
        self._step(1)

    def previous_note(self):
        self._step(-1)

    def toggle_pin(self):
        note_id = self._current_id
        if note_id is None:
            return
        if self.editor.note_id == note_id:
            self.editor.toggle_pin()
        else:
            self.m.set_pinned(note_id, not self.m.all_notes[note_id].get("pinned"))

    def pop_out(self, note_id):
        if note_id is not None and note_id in self.m.all_notes:
            self.m.pop_out(note_id)

    def delete_current(self):
        index = self.list.currentIndex()
        if index.isValid():
            self.delete(self.model.id_at(index.row()))

    def _delete_from_tools(self, note_id):
        self.delete(note_id)
        self.list.setFocus()  # Ctrl+Z here brings the note back

    def delete(self, note_id):
        """Deletes the note and moves to the note that was under it in the list."""
        row = self.model.row_of(note_id)
        self._after_delete = (self.model.id_at(row + 1) or self.model.id_at(row - 1)) if row >= 0 else None
        try:
            self.m.delete_note(note_id)
        finally:
            self._after_delete = None

    def _show_row_menu(self, point):
        index = self.list.indexAt(point)
        if not index.isValid():
            return
        note_id = self.model.id_at(index.row())
        note = self.m.all_notes.get(note_id)
        if note is None:
            return
        menu = styled_menu(self)
        pinned = bool(note.get("pinned"))
        menu.addAction("Unpin" if pinned else "Pin").triggered.connect(
            lambda: self.m.set_pinned(note_id, not pinned))
        if self.m.is_sticky(note_id):
            menu.addAction("Bring it back here").triggered.connect(lambda: self.m.dock(note_id))
        else:
            menu.addAction("Open as a sticky note").triggered.connect(lambda: self.pop_out(note_id))
        menu.addSeparator()
        menu.addAction("Delete").triggered.connect(lambda: self.delete(note_id))
        menu.exec(self.list.viewport().mapToGlobal(point))

    def show_undo(self, on):
        self.undo_strip.setVisible(bool(on))

    def show_saved(self, ok=True):
        self.editor.show_saved(ok)

    # ---------- place and size ----------
    def restore_state(self, saved):
        """Size, place and the width of the list as they were. A place on a screen
        that is gone, or a size too big for this screen, is put right."""
        saved = saved if isinstance(saved, dict) else {}
        area = main_screen()

        def number(key, fallback):
            try:
                return int(saved.get(key, fallback))
            except (TypeError, ValueError):
                return fallback

        # A size saved at another Windows text size grows or shrinks with the text.
        try:
            saved_scale = float(saved.get("text_scale", 1.0))
        except (TypeError, ValueError):
            saved_scale = 1.0
        grow = theme.SCALE / saved_scale if 1.0 <= saved_scale <= 2.25 else 1.0
        smallest, usual = min_size(), default_size()
        width = int(round(number("width", DEFAULT_SIZE.width() * saved_scale) * grow))
        height = int(round(number("height", DEFAULT_SIZE.height() * saved_scale) * grow))
        # never bigger than the screen, and the smallest size gives way on a small screen
        width = min(max(smallest.width(), width), area.width() - 16)
        height = min(max(smallest.height(), height), area.height() - 48)
        if smallest.width() > width or smallest.height() > height:
            self.setMinimumSize(min(smallest.width(), width), min(smallest.height(), height))
        self.resize(width, height)
        if "x" in saved and "y" in saved:
            self.move(place_on_screen(QRect(number("x", 0), number("y", 0), width, height), connected_screens(), area))
        else:
            self.move(area.left() + max(8, (area.width() - width) // 2),
                      area.top() + max(8, (area.height() - height - 32) // 2))
        list_width = int(round(number("list_width", DEFAULT_LIST_WIDTH * saved_scale) * grow))
        list_width = max(self.list_pane.minimumWidth(), min(list_width, width - self.stack.minimumWidth()))
        self.splitter.setSizes([list_width, width - list_width])
        self._want_maximized = bool(saved.get("maximized", False))
        self._normal = (self.x(), self.y(), width, height)

    def state(self):
        x, y, width, height = self._normal or (self.x(), self.y(), self.width(), self.height())
        maximized = self.isMaximized() if self._shown_once else self._want_maximized
        return {"x": x, "y": y, "width": width, "height": height, "maximized": bool(maximized),
                "list_width": self.splitter.sizes()[0], "text_scale": theme.SCALE}

    def _state_changed(self):
        """The window was moved, resized, maximised or put back. The place is read a
        moment later, when Windows is done (a maximise comes as several steps)."""
        if self._shown_once and self.isVisible():
            self._state_timer.start()

    def _keep_state(self):
        self._state_timer.stop()
        if not self._shown_once:
            return
        special = self.windowState() & (Qt.WindowMaximized | Qt.WindowMinimized | Qt.WindowFullScreen)
        if self.isVisible() and not special:
            self._normal = (self.x(), self.y(), self.width(), self.height())
        self.m.set_setting("main_window", self.state())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._state_changed()

    def moveEvent(self, event):
        super().moveEvent(event)
        self._state_changed()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == event.Type.WindowStateChange:
            self._state_changed()

    def show_front(self):
        """Shows the window and brings it to the front, also from the taskbar."""
        if not self._shown_once:
            self._shown_once = True
            if self._want_maximized:
                self.showMaximized()
            else:
                self.show()
                self.keep_on_screen()
                self._screen_timer.start()  # once more when Windows has put the frame on
        elif self.isMinimized():
            self.setWindowState((self.windowState() & ~Qt.WindowMinimized) | Qt.WindowActive)
            self.show()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        self._keep_state()
        super().closeEvent(event)
        self.m.main_closed()
