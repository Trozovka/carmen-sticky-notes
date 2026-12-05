"""The Kantan look: one set of colours for day and one for night.

This file is kept small and free of Qt, so the sister apps (Kantan PDF,
Kantan Resizer) can copy it as it is and use the same values."""

import sys

DAY = {
    "name": "day",
    "bg": "#F7F5F0",
    "surface": "#FFFFFF",
    "text": "#1F2A30",
    "muted": "#5A6B73",
    "line": "#D9DEE1",
    "teal": "#00695C",
    "accent": "#E8590C",
    # made from the values above
    "on_teal": "#FFFFFF",  # text on a teal button
    "hover": "#E6ECEB",  # a button under the mouse
}

NIGHT = {
    "name": "night",
    "bg": "#1E272C",
    "surface": "#263238",
    "text": "#ECEFF1",
    "muted": "#9FB3BD",
    "line": "#37474F",
    "teal": "#4DB6AC",
    "accent": "#FF7043",
    "on_teal": "#1E272C",
    "hover": "#324047",
}

LOOKS = ("day", "night", "system")  # "system" = Same as Windows
LOOK_NAMES = {"day": "Day", "night": "Night", "system": "Same as Windows"}
DEFAULT_LOOK = "system"

FONT = "Segoe UI"


def windows_is_night() -> bool:
    """True when Windows itself is set to the dark look for apps."""
    if sys.platform != "win32":
        return False
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        )
        try:
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        finally:
            winreg.CloseKey(key)
        return value == 0
    except OSError:
        return False


def tokens_for(look, system_night=None) -> dict:
    """The colours for "day", "night" or "system". Anything else counts as "system"."""
    if look == "day":
        return DAY
    if look == "night":
        return NIGHT
    if system_night is None:
        system_night = windows_is_night()
    return NIGHT if system_night else DAY


def panel_qss(t) -> str:
    """Qt style sheet for the windows of the app (list, pages, forms). Notes keep their paper colours."""
    return f"""
#panel {{ background: {t['bg']}; border: 1px solid {t['line']}; }}
#panelHeader {{ background: {t['surface']}; border: none; border-bottom: 1px solid {t['line']}; }}
QLabel {{ color: {t['text']}; background: transparent; font-family: "{FONT}"; font-size: 10.5pt; }}
QLabel#panelTitle {{ font-size: 11pt; font-weight: 600; }}
QLabel#heading {{ font-size: 12pt; font-weight: 600; }}
QLabel#appName {{ font-size: 15pt; font-weight: 600; }}
QLabel#muted {{ color: {t['muted']}; font-size: 9.5pt; }}
QLabel#good {{ color: {t['teal']}; font-weight: 600; }}
QLabel#warn {{ color: {t['text']}; font-weight: 600; border-left: 4px solid {t['accent']}; padding-left: 8px; }}
QLabel#link {{ color: {t['teal']}; }}
QToolButton#iconBtn {{ border: none; border-radius: 6px; padding: 5px; background: transparent; }}
QToolButton#iconBtn:hover {{ background: {t['hover']}; }}
QToolButton#iconBtn:pressed {{ background: {t['line']}; }}
QToolButton#pinBtn {{ border: 1px dashed {t['muted']}; border-radius: 6px; padding: 4px; background: transparent; }}
QToolButton#pinBtn:hover {{ background: {t['hover']}; }}
QToolButton#pinBtn:checked {{ border: 1px solid {t['teal']}; background: {t['teal']}; }}
QPushButton {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']};
  border-radius: 6px; padding: 7px 16px; font-family: "{FONT}"; font-size: 10.5pt; }}
QPushButton:hover {{ border: 1px solid {t['teal']}; }}
QPushButton:pressed {{ background: {t['hover']}; }}
QPushButton#primary {{ color: {t['on_teal']}; background: {t['teal']}; border: 1px solid {t['teal']}; font-weight: 600; }}
QPlainTextEdit, QLineEdit {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']};
  border-radius: 6px; padding: 6px; font-family: "{FONT}"; font-size: 10.5pt;
  selection-background-color: {t['teal']}; selection-color: {t['on_teal']}; }}
QPlainTextEdit:focus, QLineEdit:focus {{ border: 1px solid {t['teal']}; }}
QRadioButton {{ color: {t['text']}; background: transparent; font-family: "{FONT}"; font-size: 10.5pt; spacing: 10px; padding: 4px 0; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border-radius: 9px; border: 2px solid {t['muted']}; background: {t['surface']}; }}
QRadioButton::indicator:checked {{ border: 5px solid {t['teal']}; width: 8px; height: 8px; background: {t['on_teal']}; }}
QScrollArea {{ background: transparent; border: none; }}
#scrollBody {{ background: transparent; }}
#noteRow {{ background: {t['surface']}; border: 1px solid {t['line']}; border-radius: 8px; }}
#noteRow:hover {{ border: 1px solid {t['teal']}; }}
#rule {{ background: {t['line']}; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {t['line']}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {t['muted']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QToolTip {{ color: {t['text']}; background: {t['surface']}; border: 1px solid {t['line']}; padding: 4px; }}
"""


def menu_qss(t) -> str:
    """Qt style sheet for menus (the gear menu, the menu of the icon next to the clock)."""
    return f"""
QMenu {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['line']}; padding: 6px;
  font-family: "{FONT}"; font-size: 10.5pt; }}
QMenu::item {{ padding: 8px 22px 8px 12px; border-radius: 5px; }}
QMenu::item:selected {{ background: {t['hover']}; color: {t['text']}; }}
QMenu::icon {{ padding-left: 10px; }}
QMenu::separator {{ height: 1px; background: {t['line']}; margin: 5px 8px; }}
"""
