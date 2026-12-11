"""The look of the app: one set of colours, the same as the sister desktop tools
(teal top bar, white and cream surfaces). There is one look only.

This file is free of Qt, so it can be read and tested without a screen."""

LOOK = {
    "bg": "#F7F5F0",  # cream, behind everything
    "surface": "#FFFFFF",
    "text": "#1F2A30",
    "muted": "#5A6B73",
    "line": "#D9DEE1",
    "teal": "#00695C",  # the top bar and the main buttons
    "accent": "#E8590C",
    # made from the values above
    "teal_strong": "#00574C",  # a teal button under the mouse
    "on_teal": "#FFFFFF",  # text on teal
    "teal_soft": "#E5F0EF",  # the chosen row (teal at 10 % on white)
    "hover": "#EEF1F0",  # a button or a row under the mouse
    "bar_hover": "#247F74",  # a button on the top bar under the mouse (white at 14 % on teal)
    "danger": "#B3261E",
}

# The "Note deleted. Undo" bar is dark on purpose, so it stands out on any paper colour.
UNDO_BAR = {"bg": "#1E272C", "line": "#9FB3BD", "text": "#ECEFF1", "action": "#FF7043"}

FONT = "Segoe UI"
BASE_TEXT_PT = 12  # no text of the app is smaller than this
RADIUS = 6
BASE_BAR_HEIGHT = 52

# ---------- the Windows "Text size" setting ----------
# Windows has a setting "Text size" (Settings > Accessibility), from 100 to 225 %.
# The app follows it: all its text, and the sizes that depend on text, grow by
# that factor. It is read once, at the start.
SCALE = 1.0
TEXT_PT = BASE_TEXT_PT
BAR_HEIGHT = BASE_BAR_HEIGHT
TEXT_SIZE_SWITCH = "CARMEN_STICKY_NOTES_TEXT_SIZE"  # for the author: a percent that is used in place of the Windows setting


def scale_from(percent) -> float:
    """The factor for a "Text size" percent. Windows allows 100 to 225; anything odd counts as 100."""
    try:
        value = int(str(percent).strip())
    except (TypeError, ValueError):
        return 1.0
    if value < 100:
        return 1.0
    return min(value, 225) / 100.0


def _windows_percent():
    import sys

    if sys.platform != "win32":
        return 100
    try:
        import winreg

        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Accessibility")
        try:
            value, _kind = winreg.QueryValueEx(key, "TextScaleFactor")
        finally:
            winreg.CloseKey(key)
        return value
    except OSError:
        return 100  # the setting was never changed


def windows_text_scale(environ=None, read=_windows_percent) -> float:
    """The factor to use: the author's switch if it is set, else the Windows setting."""
    if environ is None:
        import os

        environ = os.environ
    forced = environ.get(TEXT_SIZE_SWITCH)
    if forced:
        return scale_from(forced)
    return scale_from(read())


def set_scale(factor) -> float:
    """Sets the factor for everything made after this call. Used once at the start (and by tests)."""
    global SCALE, TEXT_PT, BAR_HEIGHT
    SCALE = max(1.0, min(float(factor), 2.25))
    TEXT_PT = pt(BASE_TEXT_PT)
    BAR_HEIGHT = px(BASE_BAR_HEIGHT)
    return SCALE


def pt(points) -> int:
    """A letter size in points at the text size in use."""
    return int(round(points * SCALE))


def px(pixels) -> int:
    """A length that depends on text (a button, a row, a window) at the text size in use."""
    return int(round(pixels * SCALE))


def base_qss(t=LOOK) -> str:
    """Rules shared by the main window and by the small windows."""
    return f"""
QLabel {{ color: {t['text']}; background: transparent; font-family: "{FONT}"; font-size: {TEXT_PT}pt; }}
QLabel#heading {{ font-size: {pt(13)}pt; font-weight: 600; }}
QLabel#appName {{ font-size: {pt(16)}pt; font-weight: 600; }}
QLabel#muted {{ color: {t['muted']}; }}
QLabel#good {{ color: {t['teal']}; font-weight: 600; }}
QLabel#warn {{ color: {t['text']}; font-weight: 600; border-left: 4px solid {t['accent']}; padding-left: 8px; }}
QPushButton {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']};
  border-radius: {RADIUS}px; padding: 7px 14px; font-family: "{FONT}"; font-size: {TEXT_PT}pt; }}
QPushButton:hover {{ background: {t['hover']}; }}
QPushButton:pressed {{ background: {t['line']}; }}
QPushButton:focus {{ border: 1px solid {t['teal']}; }}
QPushButton:disabled {{ color: {t['muted']}; }}
QPushButton#primary {{ color: {t['on_teal']}; background: {t['teal']}; border: 1px solid {t['teal']}; font-weight: 600; }}
QPushButton#primary:hover {{ background: {t['teal_strong']}; border: 1px solid {t['teal_strong']}; }}
QPushButton#primary:focus {{ border: 1px solid {t['text']}; }}
QPlainTextEdit, QLineEdit {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']};
  border-radius: {RADIUS}px; padding: 6px 9px; font-family: "{FONT}"; font-size: {TEXT_PT}pt;
  selection-background-color: {t['teal']}; selection-color: {t['on_teal']}; }}
QPlainTextEdit:focus, QLineEdit:focus {{ border: 1px solid {t['teal']}; }}
QScrollArea {{ background: transparent; border: none; }}
#scrollBody {{ background: transparent; }}
#rule {{ background: {t['line']}; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t['line']}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {t['muted']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QToolTip {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']}; padding: 4px;
  font-family: "{FONT}"; font-size: {TEXT_PT}pt; }}
"""


def panel_qss(t=LOOK) -> str:
    """The small windows (How to use, Check for updates, Suggest an improvement, About)."""
    return base_qss(t) + f"""
#panel {{ background: {t['bg']}; border: 1px solid {t['teal']}; }}
#panelHeader {{ background: {t['teal']}; border: none; }}
QLabel#panelTitle {{ color: {t['on_teal']}; font-size: {pt(13)}pt; font-weight: 600; }}
QToolButton#iconBtn {{ border: none; border-radius: {RADIUS}px; padding: 5px; background: transparent; }}
QToolButton#iconBtn:hover {{ background: {t['bar_hover']}; }}
QToolButton#iconBtn:pressed {{ background: {t['teal_strong']}; }}
"""


def combo_arrow_qss(arrow_url, selector="QComboBox") -> str:
    """The small arrow of a list box, drawn from the app's own picture."""
    return (
        f"{selector}::drop-down {{ border: none; width: {px(24)}px; }}"
        f'{selector}::down-arrow {{ image: url("{arrow_url}"); width: {px(12)}px; height: {px(12)}px; }}'
    )


def window_qss(arrow_url, t=LOOK) -> str:
    """The main window: teal top bar, the list of notes on the left, the note on the right."""
    return base_qss(t) + combo_arrow_qss(arrow_url, "QComboBox#sizeBox") + f"""
#mainWindow {{ background: {t['bg']}; }}
#topBar {{ background: {t['teal']}; border: none; }}
QLabel#brand {{ color: {t['on_teal']}; font-size: {pt(14)}pt; font-weight: 600; }}
QToolButton#barBtn {{ border: none; border-radius: {px(20)}px; background: transparent; }}
QToolButton#barBtn:hover, QToolButton#barBtn:focus {{ background: {t['bar_hover']}; }}
QToolButton#barBtn:pressed {{ background: {t['teal_strong']}; }}
#listPane {{ background: {t['bg']}; border: none; border-right: 1px solid {t['line']}; }}
#editorPane, #editorTools, #statusRow {{ background: {t['surface']}; }}
#editorTools {{ border: none; border-bottom: 1px solid {t['line']}; }}
#statusRow {{ border: none; border-top: 1px solid {t['line']}; }}
QListView#noteList {{ background: {t['bg']}; border: none; outline: none; }}
QToolButton#toolBtn {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']};
  border-radius: {RADIUS}px; padding: 5px 9px; font-family: "{FONT}"; font-size: {TEXT_PT}pt; }}
QToolButton#toolBtn:hover {{ background: {t['hover']}; }}
QToolButton#toolBtn:pressed {{ background: {t['line']}; }}
QToolButton#toolBtn:focus {{ border: 1px solid {t['teal']}; }}
QToolButton#toolBtn:checked {{ color: {t['on_teal']}; background: {t['teal']}; border: 1px solid {t['teal']}; }}
QToolButton#toolBtn:disabled {{ color: {t['muted']}; }}
QToolButton#newBtn {{ color: {t['on_teal']}; background: {t['teal']}; border: 1px solid {t['teal']};
  border-radius: {RADIUS}px; padding: 6px 12px; font-family: "{FONT}"; font-size: {TEXT_PT}pt; font-weight: 600; }}
QToolButton#newBtn:hover {{ background: {t['teal_strong']}; border: 1px solid {t['teal_strong']}; }}
QToolButton#newBtn:focus {{ border: 1px solid {t['text']}; }}
QComboBox#sizeBox {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']};
  border-radius: {RADIUS}px; padding: 4px 8px; font-family: "{FONT}"; font-size: {TEXT_PT}pt; }}
QComboBox#sizeBox:hover {{ background: {t['hover']}; }}
QComboBox#sizeBox:focus {{ border: 1px solid {t['teal']}; }}
QComboBox#sizeBox QAbstractItemView {{ background: {t['surface']}; color: {t['text']};
  selection-background-color: {t['teal_soft']}; selection-color: {t['text']}; outline: none; }}
QComboBox#sizeBox QAbstractItemView::item {{ padding: 6px 10px; min-height: {px(24)}px; }}
#undoStrip {{ background: {UNDO_BAR['bg']}; border-radius: {RADIUS}px; }}
#undoStrip QLabel {{ color: {UNDO_BAR['text']}; }}
#undoStrip QPushButton {{ color: {UNDO_BAR['action']}; background: transparent; border: none; font-weight: 700;
  padding: 4px 10px; }}
#undoStrip QPushButton:hover, #undoStrip QPushButton:focus {{ text-decoration: underline; }}
QSplitter::handle {{ background: {t['line']}; }}
"""


def menu_qss(t=LOOK) -> str:
    """Menus: the gear menu, the colour menu, the menu of the icon next to the clock."""
    return f"""
QMenu {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['line']}; border-radius: 8px;
  padding: 6px; font-family: "{FONT}"; font-size: {TEXT_PT}pt; }}
QMenu::item {{ padding: 9px 24px 9px 14px; border-radius: 5px; }}
QMenu::item:selected {{ background: {t['hover']}; color: {t['text']}; }}
QMenu::item:disabled {{ color: {t['muted']}; }}
QMenu::icon {{ padding-left: 10px; }}
QMenu::separator {{ height: 1px; background: {t['line']}; margin: 5px 8px; }}
QMenu::right-arrow {{ width: 10px; height: 10px; margin-right: 6px; }}
"""
