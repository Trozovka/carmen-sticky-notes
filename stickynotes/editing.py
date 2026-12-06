"""Writing in a note: the note font, bold, italic and the letter sizes.

The same rules are used by a sticky note and by the note shown in the main
window. A class that uses `NoteFormatting` has these parts:
`body` (QTextEdit), `bold_btn`, `italic_btn`, `size_combo`,
`_preferred_font_size` and `request_save()`."""

from PySide6.QtGui import QFont, QImage, QKeySequence, QPaintDevice, QShortcut, QTextCharFormat, QTextCursor
from PySide6.QtCore import Qt

from . import theme
from .fonts import NOTE_FONT_FAMILY, NOTE_FONT_SIZE

FONT_SIZES = [10, 11, 12, 14, 16, 18, 20, 24, 28, 32, 36, 40, 48, 56, 64, 72]
DEFAULT_FONT_SIZE = NOTE_FONT_SIZE
DEFAULT_FONT_FAMILY = NOTE_FONT_FAMILY
OLD_DEFAULT_FONT_SIZE = 12  # up to v1.4.0 (Calibri 12)
FONT_VERSION = 2


class _BiggerLetters(QImage):
    """Tells the text of a note that one point is bigger, by the Windows text size."""

    def __init__(self, factor):
        super().__init__(1, 1, QImage.Format_ARGB32)
        self._factor = factor

    def metric(self, what):
        value = super().metric(what)
        if what in (QPaintDevice.PdmDpiX, QPaintDevice.PdmDpiY):
            return int(round(value * self._factor))
        return value


def show_note_text_bigger(body):
    """The letters of a note are SHOWN bigger by the Windows text size. The note
    itself is not changed: a letter size of 14 is saved as 14 and the size list says 14."""
    if theme.SCALE <= 1.0:
        return
    body._bigger_letters = _BiggerLetters(theme.SCALE)  # kept, or it would be thrown away while in use
    body.document().documentLayout().setPaintDevice(body._bigger_letters)


class NoteFormatting:
    def _add_format_keys(self):
        """Ctrl+B and Ctrl+I while writing."""
        for keys, button in (("Ctrl+B", self.bold_btn), ("Ctrl+I", self.italic_btn)):
            shortcut = QShortcut(QKeySequence(keys), self.body)
            shortcut.setContext(Qt.WidgetShortcut)
            shortcut.activated.connect(button.click)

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
