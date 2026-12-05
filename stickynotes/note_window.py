"""One note: a small window without a Windows frame, with rich text."""

import time
import uuid

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QAction, QFont, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QMenu,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, icons, theme
from .chrome import DragHeader, EdgeResizer, connected_screens, main_screen, place_on_screen
from .fonts import NOTE_FONT_FAMILY, NOTE_FONT_SIZE
from .palette import COLOR_NAMES, DEFAULT_COLOR, PALETTE

HEADER_ICON = QSize(18, 18)
FONT_SIZES = [10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72]
DEFAULT_FONT_SIZE = NOTE_FONT_SIZE
DEFAULT_FONT_FAMILY = NOTE_FONT_FAMILY
OLD_DEFAULT_FONT_SIZE = 12  # up to v1.4.0 (Calibri 12)
FONT_VERSION = 2


class NoteWindow(QWidget):
    # Emitted when the window is closed (X, Alt+F4, etc.): the note's data
    # is NOT deleted, just no longer shown. See delete_requested for that.
    window_closed = Signal(str)
    delete_requested = Signal(str)
    notes_list_requested = Signal()
    changed = Signal()
    new_note_requested = Signal()

    _RESIZE_MARGIN = 6

    def __init__(self, note_id=None, data=None, parent=None):
        super().__init__(parent)
        self.note_id = note_id or str(uuid.uuid4())
        data = data or {}
        self._color_key = data.get("color", DEFAULT_COLOR)
        self._preferred_font_size = data.get("font_size", DEFAULT_FONT_SIZE)
        self._always_on_top = data.get("always_on_top", True)

        # "Last changed" moves only when the text or the colour really changes.
        self._updated_at = data.get("updated_at") or time.time()
        self._menu_tokens = theme.DAY
        self._saved_geometry = None  # set by to_dict(); None = nothing to compare with yet
        self._html_dirty = False

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(icons.app_icon())
        self.setWindowFlags(self._window_flags())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMinimumSize(236, 180)  # every button stays in view at the smallest size
        self.resize(data.get("width", 260), data.get("height", 260))
        if "x" in data and "y" in data:
            # A place saved on a screen that is no longer connected: open on the main screen.
            wanted = QRect(int(data["x"]), int(data["y"]), self.width(), self.height())
            self.move(place_on_screen(wanted, connected_screens(), main_screen()))

        self._build_ui()
        self._resizer = EdgeResizer(self, self._RESIZE_MARGIN)
        self._apply_color(self._color_key)

        if data.get("html"):
            self.body.setHtml(data["html"])
        self._use_note_font(first_time=data.get("font_v") != FONT_VERSION and bool(data))
        self._select_font_size(self._preferred_font_size)

        # The note as it is saved. The HTML is built again only after the text
        # changed, never for a move or a resize.
        self._html = self.body.toHtml()
        self._html_dirty = False
        self._saved_geometry = None

        self.body.textChanged.connect(self._on_text_changed)
        self.body.cursorPositionChanged.connect(self._sync_toolbar_to_cursor)

    # ---------- UI construction ----------
    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.frame = QFrame(self)
        self.frame.setObjectName("noteFrame")
        outer.addWidget(self.frame)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 4)
        shadow.setColor(Qt.black)
        self.frame.setGraphicsEffect(shadow)

        frame_layout = QVBoxLayout(self.frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)

        frame_layout.addWidget(self._build_header())

        self.body = QTextEdit(self.frame)
        self.body.setFrameShape(QFrame.NoFrame)
        self.body.setAcceptRichText(True)
        default_font = QFont(DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE)
        self.body.setFont(default_font)
        frame_layout.addWidget(self.body, 1)

        frame_layout.addWidget(self._build_toolbar())

    def _header_button(self, tooltip):
        button = QToolButton(self.header)
        button.setIconSize(HEADER_ICON)
        button.setToolTip(tooltip)
        button.setAccessibleName(tooltip)
        return button

    def _build_header(self):
        self.header = DragHeader(self, on_moved=self._geometry_changed, parent=self.frame)
        self.header.setObjectName("noteHeader")
        self.header.setFixedHeight(40)
        layout = QHBoxLayout(self.header)
        layout.setContentsMargins(8, 4, 6, 4)
        layout.setSpacing(6)

        # The pin is always the first thing at the far left.
        self.pin_btn = self._header_button("")
        self.pin_btn.setCheckable(True)
        self.pin_btn.setChecked(self._always_on_top)
        layout.addWidget(self.pin_btn)
        self.pin_btn.clicked.connect(self._toggle_pin)

        layout.addStretch(1)

        self.new_btn = self._header_button("New note")
        layout.addWidget(self.new_btn)
        self.new_btn.clicked.connect(self.new_note_requested.emit)

        self.notes_list_btn = self._header_button("Notes List")
        layout.addWidget(self.notes_list_btn)
        self.notes_list_btn.clicked.connect(self.notes_list_requested.emit)

        self.close_btn = self._header_button("Close (the note is kept; the bin below deletes it)")
        layout.addWidget(self.close_btn)
        self.close_btn.clicked.connect(self.close)

        return self.header

    def _build_toolbar(self):
        self.toolbar = QWidget(self.frame)
        layout = QHBoxLayout(self.toolbar)
        layout.setContentsMargins(6, 2, 6, 8)
        layout.setSpacing(5)

        self.bold_btn = QToolButton(self.toolbar)
        self.bold_btn.setText("B")
        self.bold_btn.setCheckable(True)
        bold_font = QFont()
        bold_font.setBold(True)
        self.bold_btn.setFont(bold_font)
        self.bold_btn.setFixedWidth(30)
        self.bold_btn.clicked.connect(self._toggle_bold)
        layout.addWidget(self.bold_btn)

        self.italic_btn = QToolButton(self.toolbar)
        self.italic_btn.setText("I")
        self.italic_btn.setCheckable(True)
        italic_font = QFont()
        italic_font.setItalic(True)
        self.italic_btn.setFont(italic_font)
        self.italic_btn.setFixedWidth(30)
        self.italic_btn.clicked.connect(self._toggle_italic)
        layout.addWidget(self.italic_btn)

        layout.addSpacing(4)

        self.size_combo = QComboBox(self.toolbar)
        self.size_combo.setFont(QFont("Segoe UI", 10))
        for size in FONT_SIZES:
            self.size_combo.addItem(str(size), size)
        self.size_combo.setFixedWidth(64)
        self.size_combo.setMinimumHeight(26)
        self.size_combo.currentIndexChanged.connect(self._apply_font_size)
        layout.addWidget(self.size_combo)

        # The colour button: nobody finds a right-click.
        self.color_btn = QToolButton(self.toolbar)
        self.color_btn.setIconSize(HEADER_ICON)
        self.color_btn.setToolTip("Colour of this note")
        self.color_btn.setAccessibleName("Colour of this note")
        self.color_btn.clicked.connect(self._show_color_menu)
        layout.addWidget(self.color_btn)

        layout.addStretch(1)

        # The bin sits in the corner of every note, also at the smallest size.
        self.delete_btn = QToolButton(self.toolbar)
        self.delete_btn.setIconSize(HEADER_ICON)
        self.delete_btn.setToolTip("Delete this note")
        self.delete_btn.setAccessibleName("Delete this note")
        self.delete_btn.clicked.connect(lambda: self.delete_requested.emit(self.note_id))
        layout.addWidget(self.delete_btn)

        return self.toolbar

    # ---------- the note font ----------
    def _use_note_font(self, first_time=False):
        """Every note is written in the note font. A note saved by an older
        version (Calibri 12) is moved to it once; sizes the user chose are kept."""
        doc = self.body.document()
        doc.setDefaultFont(QFont(DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE))
        cursor = QTextCursor(doc)
        cursor.select(QTextCursor.Document)
        fmt = QTextCharFormat()
        fmt.setFontFamilies([DEFAULT_FONT_FAMILY])
        if first_time and self._preferred_font_size == OLD_DEFAULT_FONT_SIZE:
            sizes = set()
            block = doc.begin()
            while block.isValid():
                it = block.begin()
                while not it.atEnd():
                    sizes.add(int(it.fragment().charFormat().fontPointSize()))
                    it += 1
                block = block.next()
            if sizes <= {0, OLD_DEFAULT_FONT_SIZE}:
                fmt.setFontPointSize(DEFAULT_FONT_SIZE)
                self._preferred_font_size = DEFAULT_FONT_SIZE
        cursor.mergeCharFormat(fmt)
        # what is typed next, also into an empty note, uses the same font
        typing = QTextCharFormat()
        typing.setFontFamilies([DEFAULT_FONT_FAMILY])
        typing.setFontPointSize(self._preferred_font_size)
        self.body.mergeCurrentCharFormat(typing)

    # ---------- always-on-top toggle ----------
    def _window_flags(self):
        flags = Qt.FramelessWindowHint | Qt.Tool
        if self._always_on_top:
            flags |= Qt.WindowStaysOnTopHint
        return flags

    def _show_pin_state(self):
        """Pinned: a dark button with a light, upright pin. Not pinned: an outline pin, tilted, in a dashed frame."""
        on = self._always_on_top
        colors = PALETTE.get(self._color_key, PALETTE[DEFAULT_COLOR])
        self.pin_btn.setToolTip(
            "Pinned: this note stays on top of other windows. Click to unpin."
            if on
            else "Not pinned: other windows can cover this note. Click to pin it on top."
        )
        if on:
            self.pin_btn.setIcon(icons.icon("pin_on", colors["body"]))
            self.pin_btn.setStyleSheet(
                f"QToolButton {{ background-color: {colors['text']};"
                f" border: 2px solid {colors['text']}; border-radius: 6px; padding: 3px 5px; }}"
                f"QToolButton:hover {{ background-color: {self._tint(colors['text'], 200)}; }}"
            )
        else:
            self.pin_btn.setIcon(icons.icon("pin_off", colors["text"]))
            self.pin_btn.setStyleSheet(
                f"QToolButton {{ background-color: transparent;"
                f" border: 2px dashed {self._tint(colors['text'], 110)}; border-radius: 6px; padding: 3px 5px; }}"
                f"QToolButton:hover {{ background-color: {self._tint(colors['text'], 40)}; }}"
            )

    def _toggle_pin(self):
        self._always_on_top = self.pin_btn.isChecked()
        self._show_pin_state()
        pos, size = self.pos(), self.size()
        self.setWindowFlags(self._window_flags())
        self.resize(size)
        self.move(pos)
        self.show()
        self.request_save()

    # ---------- colour of this note, delete ----------
    def set_menu_theme(self, tokens):
        """The menus of a note follow the day or night look; the paper does not."""
        self._menu_tokens = tokens

    def _add_color_actions(self, menu):
        line = self._menu_tokens["muted"]
        for key in PALETTE:
            action = QAction(icons.swatch(PALETTE[key]["body"], line), COLOR_NAMES[key], menu)
            action.triggered.connect(lambda checked=False, k=key: self._apply_color(k, persist=True))
            menu.addAction(action)

    def color_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet(theme.menu_qss(self._menu_tokens))
        self._add_color_actions(menu)
        return menu

    def _show_color_menu(self):
        self.color_menu().exec(self.color_btn.mapToGlobal(self.color_btn.rect().bottomLeft()))

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        menu.setStyleSheet(theme.menu_qss(self._menu_tokens))
        color_menu = menu.addMenu("Colour")
        color_menu.setStyleSheet(theme.menu_qss(self._menu_tokens))
        self._add_color_actions(color_menu)
        menu.addSeparator()
        delete_action = QAction("Delete this note", menu)
        delete_action.triggered.connect(lambda: self.delete_requested.emit(self.note_id))
        menu.addAction(delete_action)
        menu.exec(event.globalPos())

    # ---------- color ----------
    @staticmethod
    def _tint(hex_color, alpha):
        hex_color = hex_color.lstrip("#")
        r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
        return f"rgba({r}, {g}, {b}, {alpha})"

    def _apply_color(self, key, persist=False):
        if persist and key != self._color_key:
            self._updated_at = time.time()  # a new colour is a real change
        self._color_key = key
        colors = PALETTE.get(key, PALETTE[DEFAULT_COLOR])
        self.frame.setStyleSheet(
            f"#noteFrame {{ background-color: {colors['body']}; border-radius: 10px; }}"
        )
        self.header.setStyleSheet(
            f"#noteHeader {{ background-color: {colors['header']};"
            " border-top-left-radius: 10px; border-top-right-radius: 10px; }"
        )

        resting = self._tint(colors["text"], 20)
        tint = self._tint(colors["text"], 40)
        tint_hover = self._tint(colors["text"], 60)
        tint_pressed = self._tint(colors["text"], 85)
        button_qss = (
            f"QToolButton {{ color: {colors['text']}; border: none; border-radius: 5px;"
            f" padding: 4px 6px; background-color: {resting}; }}"
            f"QToolButton:hover {{ background-color: {tint}; }}"
            f"QToolButton:pressed {{ background-color: {tint_pressed}; }}"
            f"QToolButton:checked {{ background-color: {tint_hover}; }}"
        )
        for btn in (self.new_btn, self.notes_list_btn, self.close_btn, self.bold_btn, self.italic_btn,
                    self.color_btn, self.delete_btn):
            btn.setStyleSheet(button_qss)
        for btn, name in ((self.new_btn, "plus"), (self.notes_list_btn, "list"), (self.close_btn, "close"),
                          (self.color_btn, "colours"), (self.delete_btn, "bin")):
            btn.setIcon(icons.icon(name, colors["text"]))
        self._show_pin_state()

        self.body.setStyleSheet(f"background: transparent; border: none; color: {colors['text']};")

        self.size_combo.setStyleSheet(
            f"QComboBox {{ color: {colors['text']}; background-color: {tint}; border: none;"
            f" border-radius: 5px; padding: 2px 8px; }}"
            f"QComboBox:hover {{ background-color: {tint_hover}; }}"
            f"QComboBox QAbstractItemView {{ background-color: white; color: #2A2A2A;"
            f" selection-background-color: {colors['header']}; outline: none; }}"
            f"QComboBox QAbstractItemView::item {{ padding: 6px 10px; min-height: 22px; }}"
        )

        if persist:
            self.request_save()

    # ---------- formatting ----------
    def _toggle_bold(self):
        fmt = QTextCharFormat()
        fmt.setFontWeight(QFont.Bold if self.bold_btn.isChecked() else QFont.Normal)
        self.body.mergeCurrentCharFormat(fmt)
        self.body.setFocus()
        # mergeCurrentCharFormat with no selection doesn't fire textChanged,
        # so without this, toggling bold with nothing selected wouldn't save.
        self.request_save()

    def _toggle_italic(self):
        fmt = QTextCharFormat()
        fmt.setFontItalic(self.italic_btn.isChecked())
        self.body.mergeCurrentCharFormat(fmt)
        self.body.setFocus()
        self.request_save()

    def _apply_font_size(self):
        size = self.size_combo.currentData()
        if size is None:
            return
        self._preferred_font_size = size
        fmt = QTextCharFormat()
        fmt.setFontPointSize(size)
        self.body.mergeCurrentCharFormat(fmt)
        self.body.setFocus()
        self.request_save()

    def _sync_toolbar_to_cursor(self):
        fmt = self.body.currentCharFormat()
        self.bold_btn.blockSignals(True)
        self.italic_btn.blockSignals(True)
        self.bold_btn.setChecked(fmt.fontWeight() == QFont.Bold)
        self.italic_btn.setChecked(fmt.fontItalic())
        self.bold_btn.blockSignals(False)
        self.italic_btn.blockSignals(False)

        # An unset point size (0) means "inherit": without this, landing on
        # one (e.g. right after deleting text) made the size dropdown, and
        # subsequently typed text, silently drop back to the base 12pt
        # instead of whatever size the user had actually chosen.
        size = int(fmt.fontPointSize())
        families = fmt.fontFamilies() or []
        if not self.body.textCursor().hasSelection() and (size <= 0 or DEFAULT_FONT_FAMILY not in families):
            # The same after everything in the note was deleted: the font and
            # the chosen size stay.
            if size <= 0:
                size = self._preferred_font_size
            fix_fmt = QTextCharFormat()
            fix_fmt.setFontPointSize(size)
            fix_fmt.setFontFamilies([DEFAULT_FONT_FAMILY])
            self.body.mergeCurrentCharFormat(fix_fmt)
        elif size <= 0:
            size = self._preferred_font_size
        self._select_font_size(size)

    def _select_font_size(self, size):
        idx = self.size_combo.findData(size)
        self.size_combo.blockSignals(True)
        self.size_combo.setCurrentIndex(idx if idx >= 0 else self.size_combo.findData(DEFAULT_FONT_SIZE))
        self.size_combo.blockSignals(False)

    # ---------- saving ----------
    def request_save(self):
        self.changed.emit()

    def _on_text_changed(self):
        self._html_dirty = True
        self.changed.emit()

    def _geometry(self):
        return (self.x(), self.y(), self.width(), self.height())

    def _geometry_changed(self):
        """Asks for a save only when the place or the size is not the saved one."""
        if self._saved_geometry is not None and self._geometry() != self._saved_geometry:
            self.changed.emit()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._geometry_changed()

    def moveEvent(self, event):
        super().moveEvent(event)
        self._geometry_changed()

    def to_dict(self):
        if self._html_dirty:
            html = self.body.toHtml()
            if html != self._html:
                self._html = html
                self._updated_at = time.time()
            self._html_dirty = False
        self._saved_geometry = self._geometry()
        return {
            "id": self.note_id,
            "html": self._html,
            "color": self._color_key,
            "x": self.x(),
            "y": self.y(),
            "width": self.width(),
            "height": self.height(),
            "font_size": self._preferred_font_size,
            "font_v": FONT_VERSION,
            "always_on_top": self._always_on_top,
            "updated_at": self._updated_at,
        }

    def closeEvent(self, event):
        self.window_closed.emit(self.note_id)
        super().closeEvent(event)
