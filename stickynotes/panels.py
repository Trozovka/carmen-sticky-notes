"""Every window that is not a note: the Notes List with its settings menu,
How to use, Day / Night, Check for updates, Suggest an improvement, About,
and the small "Note deleted. Undo" bar."""

import time
import urllib.parse
from html.parser import HTMLParser

from PySide6.QtCore import QPoint, QSize, Qt, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QGuiApplication, QPainter
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, __version__, icons, theme
from .chrome import ICON_SIZE, Panel
from .palette import COLOR_NAMES, DEFAULT_COLOR, PALETTE
from .update_check import UpdateChecker, result_text

WEBSITE_URL = "https://captainmunar.com"
CONTACT_EMAIL = "hello@captainmunar.com"
# Windows cannot hand a very long mailto link to the mail program, so the text is kept short.
SUGGEST_MAX = 1200
WHAT_IT_IS = "Notes that stay on your desktop. They are kept on this computer only."


def open_url(url: str) -> bool:
    """Opens a web page or a mailto link with the program Windows uses for it."""
    return QDesktopServices.openUrl(QUrl(url))


# ---------- text of a note for the list ----------
class _PlainTextExtractor(HTMLParser):
    _SKIPPED_TAGS = {"style", "script", "head"}

    def __init__(self):
        super().__init__()
        self.parts = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIPPED_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag):
        if tag in self._SKIPPED_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data):
        if self._skip_depth == 0:
            self.parts.append(data)

    def text(self):
        return "".join(self.parts).strip()


def _snippet(html, length=120):
    parser = _PlainTextExtractor()
    try:
        parser.feed(html or "")
    except Exception:
        return "(empty note)"
    text = " ".join(parser.text().split())
    if not text:
        return "(empty note)"
    if len(text) > length:
        return text[: length - 1] + "…"
    return text


def _changed_text(stamp) -> str:
    try:
        return "Changed " + time.strftime("%d %b %Y, %H:%M", time.localtime(float(stamp)))
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


class _ElideLabel(QLabel):
    """One line of text. When the window is narrow the end is cut with three dots,
    so the bin beside it always stays in view."""

    def __init__(self, text, parent=None):
        super().__init__(parent)
        self._full = text
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setMinimumWidth(0)
        self.setToolTip(text)

    def full_text(self):
        return self._full

    def sizeHint(self):
        return QSize(120, self.fontMetrics().height() + 2)

    def paintEvent(self, event):
        painter = QPainter(self)
        text = self.fontMetrics().elidedText(self._full, Qt.ElideRight, self.width())
        self.style().drawItemText(
            painter, self.rect(), Qt.AlignLeft | Qt.AlignVCenter, self.palette(), True, text, self.foregroundRole()
        )


class _NoteRow(QFrame):
    """One note in the list. A click on the row opens the note. The bin is a real
    button of its own, so it gets its click first."""

    def __init__(self, note_id, on_open):
        super().__init__()
        self.setObjectName("noteRow")
        self.note_id = note_id
        self._on_open = on_open
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._on_open(self.note_id)
        super().mousePressEvent(event)


# ---------- Notes List ----------
class NotesListPanel(Panel):
    """The list of all notes. Header: pin at the far left, then the title, then
    new note, settings (the gear) and close at the right."""

    MENU_ITEMS = (
        ("how_to", "How to use", "book"),
        ("look", "Day / Night", "day_night"),
        ("updates", "Check for updates", "download"),
        ("suggest", "Suggest an improvement", "message"),
        ("about", "About", "info"),
    )

    def __init__(self, get_notes, on_open, on_new, on_delete, actions, on_top=True, on_pin_changed=None):
        """`actions`: what each settings menu item does, by key (see MENU_ITEMS)."""
        super().__init__("Notes List", on_top=on_top, resizable=True, auto_size=False)
        self._get_notes = get_notes
        self._on_open = on_open
        self._on_new = on_new
        self._on_delete = on_delete
        self._on_pin_changed = on_pin_changed
        self.setMinimumSize(280, 260)
        self.resize(340, 460)

        self.pin_btn = QToolButton(self)
        self.pin_btn.setObjectName("pinBtn")
        self.pin_btn.setIconSize(ICON_SIZE)
        self.pin_btn.setCheckable(True)
        self.pin_btn.setChecked(on_top)
        self.pin_btn.clicked.connect(self._toggle_pin)
        self.left_slot.addWidget(self.pin_btn)

        self.new_btn = self.icon_button("plus", "New note")
        self.new_btn.clicked.connect(self._new_clicked)
        self.right_slot.addWidget(self.new_btn)

        self.settings_btn = self.icon_button("gear", "Settings")
        self.settings_btn.clicked.connect(self._show_settings_menu)
        self.right_slot.addWidget(self.settings_btn)

        self.settings_menu = QMenu(self)
        self.menu_actions = {}
        for key, text, _icon in self.MENU_ITEMS:
            action = QAction(text, self.settings_menu)
            action.triggered.connect(actions[key])
            self.settings_menu.addAction(action)
            self.menu_actions[key] = action

        self.body.setContentsMargins(10, 10, 10, 10)
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self._rows_host = QWidget()
        self._rows_host.setObjectName("scrollBody")
        self._rows = QVBoxLayout(self._rows_host)
        self._rows.setContentsMargins(0, 0, 4, 0)
        self._rows.setSpacing(8)
        self.scroll.setWidget(self._rows_host)
        self.scroll.viewport().setAutoFillBackground(False)
        self.body.addWidget(self.scroll, 1)

        self.rows = []  # the rows now shown, newest change first
        self._shown = None
        self.finish()
        self.apply_theme(self._tokens)

    # ---------- look ----------
    def apply_theme(self, tokens):
        super().apply_theme(tokens)
        self.settings_menu.setStyleSheet(theme.menu_qss(tokens))
        for key, _text, icon_name in self.MENU_ITEMS:
            self.menu_actions[key].setIcon(icons.icon(icon_name, tokens["teal"]))
        self._show_pin_state()
        if self.rows or self.isVisible():
            self.refresh()

    def _show_pin_state(self):
        on = self.is_on_top()
        t = self._tokens
        self.pin_btn.setChecked(on)
        self.pin_btn.setIcon(icons.icon("pin_on", t["on_teal"]) if on else icons.icon("pin_off", t["muted"]))
        self.pin_btn.setToolTip(
            "Pinned: this list stays on top of other windows. Click to unpin."
            if on
            else "Not pinned: other windows can cover this list. Click to pin it on top."
        )

    def _toggle_pin(self):
        self.set_on_top(self.pin_btn.isChecked())
        self._show_pin_state()
        if self._on_pin_changed is not None:
            self._on_pin_changed(self.is_on_top())

    # ---------- settings menu ----------
    def _show_settings_menu(self):
        """Opens the menu under the gear, its right edge in line with the gear."""
        self.settings_menu.ensurePolished()
        corner = self.settings_btn.mapToGlobal(self.settings_btn.rect().bottomRight())
        self.settings_menu.popup(QPoint(corner.x() - self.settings_menu.sizeHint().width() + 1, corner.y() + 4))

    # ---------- rows ----------
    def _new_clicked(self):
        self._on_new()
        self.refresh()

    def refresh(self):
        while self._rows.count():
            item = self._rows.takeAt(0)
            if item.widget() is not None:
                item.widget().setParent(None)  # gone from view at once
                item.widget().deleteLater()
        self.rows = []
        t = self._tokens
        notes = sorted(self._get_notes().values(), key=lambda n: n.get("updated_at", 0), reverse=True)
        self._shown = self._key(notes)
        if not notes:
            empty = QLabel("No notes yet. Click the plus for a new note.")
            empty.setObjectName("muted")
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignCenter)
            self._rows.addWidget(empty)
        for note in notes:
            note_id = note.get("id")
            row = _NoteRow(note_id, self._open_and_hide)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(12, 8, 6, 8)
            row_layout.setSpacing(10)

            colors = PALETTE.get(note.get("color"), PALETTE[DEFAULT_COLOR])
            swatch = QLabel()
            swatch.setFixedSize(18, 18)
            # The line around it keeps every paper colour in view, charcoal at night too.
            swatch.setStyleSheet(
                f"background-color: {colors['body']}; border: 1px solid {t['muted']}; border-radius: 4px;"
            )
            row.swatch = swatch
            row_layout.addWidget(swatch)

            texts = QVBoxLayout()
            texts.setSpacing(1)
            row.text_label = _ElideLabel(_snippet(note.get("html", "")))
            texts.addWidget(row.text_label)
            row.changed_label = _ElideLabel(_changed_text(note.get("updated_at")))
            row.changed_label.setObjectName("muted")
            texts.addWidget(row.changed_label)
            row_layout.addLayout(texts, 1)

            row.delete_btn = QToolButton()
            row.delete_btn.setObjectName("iconBtn")
            row.delete_btn.setIcon(icons.icon("bin", t["muted"]))
            row.delete_btn.setIconSize(ICON_SIZE)
            row.delete_btn.setCursor(Qt.ArrowCursor)
            row.delete_btn.setToolTip("Delete this note")
            row.delete_btn.clicked.connect(lambda checked=False, nid=note_id: self._delete_clicked(nid))
            row_layout.addWidget(row.delete_btn)

            self._rows.addWidget(row)
            self.rows.append(row)
        self._rows.addStretch(1)

    @staticmethod
    def _key(notes):
        return [(n.get("id"), n.get("updated_at"), n.get("color")) for n in notes]

    def refresh_if_changed(self):
        """Draws the rows again only when a note was added, deleted or really changed."""
        notes = sorted(self._get_notes().values(), key=lambda n: n.get("updated_at", 0), reverse=True)
        if self._key(notes) != self._shown:
            self.refresh()

    def _open_and_hide(self, note_id):
        self._on_open(note_id)
        self.hide()

    def _delete_clicked(self, note_id):
        self._on_delete(note_id)
        self.refresh()


# ---------- How to use ----------
def how_to_sections(data_path):
    """The help page, as (heading, text) pairs. Simple English, short sentences."""
    return [
        (
            "The icon next to the clock",
            f"{APP_NAME} has no button on the taskbar. Its icon sits next to the clock. "
            "If you do not see it, click the small arrow there. "
            "Double-click the icon to open the Notes List. "
            "Right-click it for New Note, Notes List and Quit.",
        ),
        (
            "The pin",
            "Every note has a pin at the top left. Pin on: the note stays above other windows. "
            "Pin off: other windows can cover it. The Notes List has the same pin.",
        ),
        (
            "New note",
            "Click the plus on a note or on the Notes List. Type in the note. It saves by itself.",
        ),
        (
            "Colours",
            "Click the colour button at the bottom of a note and pick a colour. "
            "A right-click on the note does the same.",
        ),
        (
            "Close and delete",
            "The cross closes a note. The note is kept. Open it again from the Notes List. "
            'The bin deletes a note at once. "Note deleted. Undo" then shows for 8 seconds. '
            "Click Undo and the note is back as it was.",
        ),
        (
            "Where the notes are kept",
            f"On this computer only, in this file:\n{data_path}\n"
            "Nothing is sent to the internet. Copy this file if you want a backup.",
        ),
        (
            "One copy only",
            f"Only one copy of {APP_NAME} runs. If you start it again, the running copy shows your notes.",
        ),
    ]


class HowToPanel(Panel):
    def __init__(self, data_path):
        super().__init__("How to use", resizable=True, auto_size=False)
        self.setMinimumSize(320, 300)
        self.resize(440, 560)
        self.body.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        host = QWidget()
        host.setObjectName("scrollBody")
        column = QVBoxLayout(host)
        column.setContentsMargins(20, 16, 20, 20)
        column.setSpacing(4)
        self.sections = how_to_sections(data_path)
        for heading, text in self.sections:
            h = QLabel(heading)
            h.setObjectName("heading")
            column.addWidget(h)
            body = QLabel(text)
            body.setWordWrap(True)
            body.setTextInteractionFlags(Qt.TextSelectableByMouse)
            column.addWidget(body)
            column.addSpacing(12)
        column.addStretch(1)
        scroll.setWidget(host)
        scroll.viewport().setAutoFillBackground(False)
        self.body.addWidget(scroll, 1)
        self.finish()
        self.apply_theme(self._tokens)

# ---------- Day / Night ----------
class LookPanel(Panel):
    """Day, Night or Same as Windows, and the paper colour of new notes.
    Every choice is used at once; there is nothing to confirm."""

    def __init__(self, settings, on_change):
        super().__init__("Day / Night")
        self._on_change = on_change
        self.setFixedWidth(330)

        self.body.addWidget(self.label("Look of the windows", "heading"))
        self.look_group = QButtonGroup(self)
        self.look_buttons = {}
        current = settings.get("look", theme.DEFAULT_LOOK)
        if current not in theme.LOOKS:
            current = theme.DEFAULT_LOOK
        for look in theme.LOOKS:
            radio = QRadioButton(theme.LOOK_NAMES[look], self)
            radio.setChecked(look == current)
            radio.toggled.connect(lambda on, value=look: on and self._on_change({"look": value}))
            self.look_group.addButton(radio)
            self.look_buttons[look] = radio
            self.body.addWidget(radio)
        self.body.addWidget(self.label("The paper colour of each note stays as you chose it.", "muted"))

        self.body.addSpacing(4)
        self.body.addWidget(self.rule())
        self.body.addSpacing(4)

        self.body.addWidget(self.label("Colour of new notes", "heading"))
        self._color = settings.get("default_color", DEFAULT_COLOR)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.color_buttons = {}
        for key in PALETTE:
            button = QToolButton(self)
            button.setFixedSize(32, 32)
            button.setToolTip(COLOR_NAMES[key])
            button.setAccessibleName(COLOR_NAMES[key])
            button.clicked.connect(lambda checked=False, value=key: self._pick_color(value))
            self.color_buttons[key] = button
            row.addWidget(button)
        row.addStretch(1)
        self.body.addLayout(row)
        self.color_name = self.label("", "muted")
        self.body.addWidget(self.color_name)
        self.finish()
        self.apply_theme(self._tokens)

    def sync(self, settings):
        """Shows what is set now (the window may have been made some time ago)."""
        current = settings.get("look", theme.DEFAULT_LOOK)
        radio = self.look_buttons.get(current if current in theme.LOOKS else theme.DEFAULT_LOOK)
        for button in self.look_buttons.values():
            button.blockSignals(True)
        radio.setChecked(True)
        for button in self.look_buttons.values():
            button.blockSignals(False)
        self._color = settings.get("default_color", DEFAULT_COLOR)
        self._show_colors()

    def _pick_color(self, key):
        self._color = key
        self._show_colors()
        self._on_change({"default_color": key})

    def _show_colors(self):
        t = self._tokens
        for key, button in self.color_buttons.items():
            chosen = key == self._color
            edge = f"3px solid {t['teal']}" if chosen else f"1px solid {t['muted']}"
            button.setStyleSheet(
                f"QToolButton {{ background-color: {PALETTE[key]['body']}; border: {edge}; border-radius: 7px; }}"
            )
        self.color_name.setText(f"New notes are {COLOR_NAMES.get(self._color, self._color).lower()}.")

    def apply_theme(self, tokens):
        super().apply_theme(tokens)
        self._show_colors()


# ---------- Check for updates ----------
class UpdatePanel(Panel):
    def __init__(self, fetch=None, opener=open_url):
        super().__init__("Check for updates")
        self._opener = opener
        self._url = None
        self.setFixedWidth(360)
        self.checker = UpdateChecker(fetch, self) if fetch is not None else UpdateChecker(parent=self)
        self.checker.finished.connect(self._show_result)

        self.body.addWidget(self.label(f"{APP_NAME} {__version__}", "heading"))
        self.status = self.label("")
        self.status.setMinimumHeight(44)
        self.status.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.body.addWidget(self.status)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        self.again_btn = QPushButton("Check again", self)
        self.again_btn.clicked.connect(self.check)
        row.addWidget(self.again_btn)
        self.download_btn = QPushButton("Open the download page", self)
        self.download_btn.setObjectName("primary")
        self.download_btn.clicked.connect(self._open_download)
        self.download_btn.hide()
        row.addWidget(self.download_btn)
        self.body.addLayout(row)
        self.finish()
        self.apply_theme(self._tokens)

    def _set_status(self, text, name=""):
        self.status.setObjectName(name)
        self.status.setText(text)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def check(self):
        self._url = None
        self.download_btn.hide()
        self.again_btn.setEnabled(False)
        self._set_status("Checking...")
        self.checker.start()

    def _show_result(self, result):
        self.again_btn.setEnabled(True)
        if result["status"] == "update_available":
            self._url = result["url"]
            self._set_status(result_text(result), "warn")
            self.download_btn.show()
        elif result["status"] == "up_to_date":
            self._set_status(result_text(result), "good")
        else:
            self._set_status(result_text(result))

    def _open_download(self):
        if self._url:
            self._opener(self._url)


# ---------- Suggest an improvement ----------
def suggestion_mail_url(text: str, reply_to: str = "") -> str:
    """A mailto link with the suggestion ready. The user's own mail program sends it."""
    subject = f"{APP_NAME} suggestion (v{__version__})"
    body = text.strip()[:SUGGEST_MAX]
    reply_to = " ".join(reply_to.split())[:200]
    if reply_to:
        body += f"\n\nReply to: {reply_to}"
    return (
        f"mailto:{CONTACT_EMAIL}?subject={urllib.parse.quote(subject)}"
        f"&body={urllib.parse.quote(body)}"
    )


class SuggestPanel(Panel):
    def __init__(self, opener=open_url):
        super().__init__("Suggest an improvement")
        self._opener = opener
        self.setFixedWidth(420)

        self.body.addWidget(self.label("What would you like?", "heading"))
        self.body.addWidget(self.label("Something missing, something wrong, something hard to find."))
        self.text = QPlainTextEdit(self)
        self.text.setFixedHeight(130)
        self.text.setTabChangesFocus(True)
        self.body.addWidget(self.text)
        self.body.addWidget(self.label("Your email (optional, if you want a reply)"))
        self.email = QLineEdit(self)
        self.body.addWidget(self.email)
        self.status = self.label("")
        self.body.addWidget(self.status)
        self.body.addWidget(
            self.label(
                f'"Send by email" opens your own mail program with this text, ready to go to {CONTACT_EMAIL}. '
                f"{APP_NAME} itself sends nothing.",
                "muted",
            )
        )
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        self.cancel_btn = QPushButton("Cancel", self)
        self.cancel_btn.clicked.connect(self.close)
        row.addWidget(self.cancel_btn)
        self.send_btn = QPushButton("Send by email", self)
        self.send_btn.setObjectName("primary")
        self.send_btn.clicked.connect(self._send)
        row.addWidget(self.send_btn)
        self.body.addLayout(row)
        self.finish()
        self.apply_theme(self._tokens)

    def _set_status(self, text, name):
        self.status.setObjectName(name)
        self.status.setText(text)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def _send(self):
        text = self.text.toPlainText().strip()
        if len(text) < 5:
            self._set_status("Please write a few words first.", "warn")
            self.text.setFocus()
            return
        if len(text) > SUGGEST_MAX:
            self._set_status(f"Please make it shorter: {SUGGEST_MAX} letters at most. Now {len(text)}.", "warn")
            self.text.setFocus()
            return
        opened = False
        try:
            opened = bool(self._opener(suggestion_mail_url(text, self.email.text())))
        except Exception:
            opened = False
        if opened:
            self._set_status("Your mail program was opened. Press Send there.", "good")
        else:
            self._set_status(f"No mail program opened. Please write to {CONTACT_EMAIL}.", "warn")


# ---------- About ----------
class AboutPanel(Panel):
    def __init__(self):
        super().__init__(f"About {APP_NAME}")
        self.setFixedWidth(360)
        self.body.setSpacing(8)
        self.name_label = self.label(APP_NAME, "appName")
        self.body.addWidget(self.name_label)
        self.version_label = self.label(f"Version {__version__}", "muted")
        self.body.addWidget(self.version_label)
        self.body.addSpacing(4)
        self.what_label = self.label(WHAT_IT_IS)
        self.body.addWidget(self.what_label)
        self.maker_label = self.label("Made by John Winsome Munar, Master Mariner")
        self.body.addWidget(self.maker_label)
        self.website_label = self.label("")
        self.website_label.setOpenExternalLinks(True)
        self.body.addWidget(self.website_label)
        self.email_label = self.label("")
        self.email_label.setOpenExternalLinks(True)
        self.body.addWidget(self.email_label)
        self.licence_label = self.label("Open source, GPLv3")
        self.body.addWidget(self.licence_label)
        self.finish()
        self.apply_theme(self._tokens)

    def apply_theme(self, tokens):
        super().apply_theme(tokens)
        link = f'style="color: {tokens["teal"]};"'
        self.website_label.setText(f'Website: <a {link} href="{WEBSITE_URL}">{WEBSITE_URL}</a>')
        self.email_label.setText(f'Email: <a {link} href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>')


# ---------- Note deleted. Undo ----------
class UndoBar(QFrame):
    """A small bar, "Note deleted.  Undo", shown where the deleted note was.
    It is its own window, so it also works when no note is left open."""

    def __init__(self, on_undo):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setWindowTitle("Note deleted")
        self.setObjectName("undoBar")
        row = QHBoxLayout(self)
        row.setContentsMargins(16, 8, 8, 8)
        row.setSpacing(12)
        self.label = QLabel("Note deleted.")
        row.addWidget(self.label)
        self.undo_btn = QPushButton("Undo")
        self.undo_btn.setCursor(Qt.PointingHandCursor)
        self.undo_btn.setToolTip("Bring the note back")
        self.undo_btn.clicked.connect(on_undo)
        row.addWidget(self.undo_btn)
        self.apply_theme(theme.DAY)

    def apply_theme(self, tokens):
        # The bar is always dark, so it stands out on any note; the Undo word takes the orange.
        night = theme.NIGHT
        self.setStyleSheet(
            f"#undoBar {{ background: {night['bg']}; border: 1px solid {night['muted']}; border-radius: 6px; }}"
            f"QLabel {{ color: {night['text']}; font-family: '{theme.FONT}'; font-size: 10.5pt; }}"
            f"QPushButton {{ color: {night['accent']}; background: transparent; border: none;"
            f" font-family: '{theme.FONT}'; font-size: 10.5pt; font-weight: bold; padding: 4px 10px; }}"
            "QPushButton:hover { text-decoration: underline; }"
        )

    def show_at(self, anchor):
        """anchor: the rectangle of the deleted note (or of the Notes List)."""
        self.adjustSize()
        screen = QGuiApplication.screenAt(anchor.center()) if anchor is not None else None
        screen = screen or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        if anchor is not None:
            x = anchor.center().x() - self.width() // 2
            y = anchor.center().y() - self.height() // 2
        else:
            x = area.center().x() - self.width() // 2
            y = area.bottom() - self.height() - 60
        x = max(area.left() + 8, min(x, area.right() - self.width() - 8))
        y = max(area.top() + 8, min(y, area.bottom() - self.height() - 8))
        self.move(x, y)
        self.show()
        self.raise_()
