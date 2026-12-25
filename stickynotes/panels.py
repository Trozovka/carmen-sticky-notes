"""The small windows of the settings menu (How to use, Check for updates,
Suggest an improvement, About) and the "Note deleted. Undo" bar.

This file is loaded only when one of them is first asked for, so it does not
slow down the start of the program."""

import urllib.parse

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, __version__, icons, theme
from .chrome import Panel, main_screen

WEBSITE_URL = "https://captainmunar.com"
CONTACT_EMAIL = "hello@captainmunar.com"
SOURCE_URL = "https://github.com/Trozovka/carmen-sticky-notes"
# GitHub Sponsors and Ko-fi are on this page, so the app holds one address that never goes stale.
SUPPORT_URL = "https://captainmunar.com/support/"
# Windows cannot hand a very long mailto link to the mail program, so the text is kept short.
SUGGEST_MAX = 1200
WHAT_IT_IS = "Notes that stay on your desktop. They are kept on this computer only."


def open_url(url: str) -> bool:
    """Opens a web page or a mailto link with the program Windows uses for it."""
    return QDesktopServices.openUrl(QUrl(url))


# ---------- How to use ----------
KEYS = (
    ("Ctrl+N", "New note"),
    ("Ctrl+F", "Search"),
    ("Esc", "Clear the search"),
    ("Ctrl+Tab", "Next note"),
    ("Ctrl+Shift+Tab", "Note before"),
    ("Ctrl+P", "Pin or unpin the note"),
    ("Ctrl+O", "Open the note as a sticky note"),
    ("Ctrl+B, Ctrl+I", "Bold, italic"),
    ("Delete", "Delete the note chosen in the list"),
    ("Ctrl+Z", "Undo the delete, when the list is in use"),
    ("Ctrl+W", "Close the window"),
    ("F1", "How to use"),
)


def how_to_sections(data_path):
    """The help page, as (heading, text) pairs. Simple English, short sentences."""
    return [
        (
            "The window",
            "Your notes are in the list on the left. Click a note and it opens on the right. "
            "Type in it. It saves by itself. The first line of a note is its title in the list.",
        ),
        (
            "New note",
            "Click New note or press Ctrl+N.",
        ),
        (
            "Search",
            "Type in the search box. The list shows only the notes with these words, "
            "in the title or in the text. The words are marked in the open note. "
            "Press Esc to see all notes again.",
        ),
        (
            "Pin",
            "Pin keeps a note at the top of the list. The other notes follow, the one changed last first.",
        ),
        (
            "Sticky note",
            "Sticky note opens the note in a small window of its own. It stays on your desktop "
            "while you work in other programs. Keep on top, the pin at the top left of a sticky "
            "note, keeps it above other windows. The cross closes the sticky note. The note is kept, and it is "
            "back in the main window.",
        ),
        (
            "Letters and colours",
            "B is bold. I is italic. The number is the letter size. "
            "The colour button changes the paper colour of the note. "
            "The colour of new notes is set in the settings menu, the gear at the top right.",
        ),
        (
            "Text size",
            f"{APP_NAME} follows the Text size setting of Windows (Settings, Accessibility). "
            "Change it there, then start the program again.",
        ),
        (
            "Delete and Undo",
            'Delete removes a note at once. "Note deleted. Undo" then shows for 8 seconds. '
            "Click Undo and the note is back as it was.",
        ),
        (
            "Keys",
            "\n".join(f"{keys}: {what}" for keys, what in KEYS),
        ),
        (
            "The icon next to the clock",
            f"Closing the window does not stop {APP_NAME}. Its icon stays next to the clock. "
            "If you do not see it, click the small arrow there. "
            "Double-click the icon to open the window again. "
            f"Right-click it for New sticky note, Open {APP_NAME} and Quit.",
        ),
        (
            "Where the notes are kept",
            f"On this computer only, in this file:\n{data_path}\n"
            "Nothing is sent to the internet. Copy this file if you want a backup.\n"
            f"To put a backup copy back, first quit {APP_NAME}: right-click the icon next to the clock, "
            f"then Quit. Then put the copy in place and start {APP_NAME} again. "
            "While it runs, it does not read the file again, and its next save writes over the copy.",
        ),
        (
            "One copy only",
            f"Only one copy of {APP_NAME} runs. If you start it again, the running copy shows its window.",
        ),
    ]


class HowToPanel(Panel):
    def __init__(self, data_path):
        super().__init__("How to use", resizable=True, auto_size=False)
        self.setMinimumSize(theme.px(360), theme.px(300))
        area = main_screen()
        self.resize(min(theme.px(520), area.width() - 16), min(theme.px(600), area.height() - 16))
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

# ---------- Check for updates ----------
class UpdatePanel(Panel):
    def __init__(self, fetch=None, opener=open_url):
        super().__init__("Check for updates")
        from .update_check import UpdateChecker  # the internet parts are loaded only here

        self._opener = opener
        self._url = None
        self.setFixedWidth(theme.px(420))
        self.checker = UpdateChecker(fetch, self) if fetch is not None else UpdateChecker(parent=self)
        self.checker.finished.connect(self._show_result)

        self.body.addWidget(self.label(f"{APP_NAME} {__version__}", "heading"))
        self.status = self.label("")
        self.status.setMinimumHeight(theme.px(52))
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
        from .update_check import result_text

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
        self.setFixedWidth(theme.px(480))

        self.body.addWidget(self.label("What would you like?", "heading"))
        self.body.addWidget(self.label("Something missing, something wrong, something hard to find."))
        self.text = QPlainTextEdit(self)
        self.text.setFixedHeight(theme.px(130))
        self.text.setTabChangesFocus(True)
        self.body.addWidget(self.text)
        self.body.addWidget(self.label("Your email (optional, if you want a reply)"))
        self.email = QLineEdit(self)
        self.body.addWidget(self.email)
        self.status = self.label("")
        self.status.hide()  # shown when there is something to say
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

    def _set_status(self, text, name):
        self.status.setObjectName(name)
        self.status.setText(text)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.status.setVisible(bool(text))
        self.adjustSize()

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
        self.setFixedWidth(theme.px(420))
        self.body.setSpacing(8)
        self.name_label = self.label(APP_NAME, "appName")
        picture = icons.header_pixmap("light", theme.px(26), self.devicePixelRatioF())
        if not picture.isNull():
            self.name_label.setText("")
            self.name_label.setWordWrap(False)  # with word wrap on, Qt gives a picture no height
            self.name_label.setPixmap(picture)
            self.name_label.setAccessibleName(APP_NAME)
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
        self.source_label = self.label("")
        self.source_label.setOpenExternalLinks(True)
        self.body.addWidget(self.source_label)
        self.support_label = self.label("")
        self.support_label.setOpenExternalLinks(True)
        self.body.addWidget(self.support_label)
        link = f'style="color: {theme.LOOK["teal"]};"'
        self.website_label.setText(f'Website: <a {link} href="{WEBSITE_URL}">{WEBSITE_URL}</a>')
        self.email_label.setText(f'Email: <a {link} href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>')
        self.source_label.setText(f'Source code: <a {link} href="{SOURCE_URL}">{SOURCE_URL.split("//")[1]}</a>')
        self.support_label.setText(f'<a {link} href="{SUPPORT_URL}">Support this app</a>')
        self.finish()


# ---------- Note deleted. Undo ----------
class UndoBar(QFrame):
    """A small bar, "Note deleted.  Undo", shown where a deleted sticky note was.
    It is its own window, so it also works when no window is left open."""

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
        # The bar is always dark, so it stands out on any note; the Undo word takes the orange.
        bar = theme.UNDO_BAR
        self.setStyleSheet(
            f"#undoBar {{ background: {bar['bg']}; border: 1px solid {bar['line']}; border-radius: 6px; }}"
            f"QLabel {{ color: {bar['text']}; font-family: '{theme.FONT}'; font-size: {theme.TEXT_PT}pt; }}"
            f"QPushButton {{ color: {bar['action']}; background: transparent; border: none;"
            f" font-family: '{theme.FONT}'; font-size: {theme.TEXT_PT}pt; font-weight: bold; padding: 4px 10px; }}"
            "QPushButton:hover { text-decoration: underline; }"
        )

    def show_at(self, anchor):
        """anchor: the rectangle of the deleted sticky note."""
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
