"""Small icons drawn by the app itself (pin, bin, gear and so on), so they look
the same on every Windows. No emoji and no font signs. Also the app icon."""

import math
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_PIXEL_SIZES = (16, 20, 24, 30, 36, 40, 48)  # sharp at 100 %, 125 %, 150 % and 200 % screens


def _assets_dir() -> Path:
    # PyInstaller unpacks packed files under sys._MEIPASS; from source they sit beside main.py.
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return root / "assets"


_app_icon = None


def app_icon() -> QIcon:
    """The Carmen Sticky Notes icon, the same for the windows and for the icon next to the clock.
    The file is read once."""
    global _app_icon
    if _app_icon is None:
        _app_icon = QIcon()
        for name in ("carmen.ico", "carmen-icon-512.png"):
            path = _assets_dir() / name
            if path.is_file():
                icon = QIcon(str(path))
                if not icon.isNull():
                    _app_icon = icon
                    break
    return _app_icon


HEADER_HEIGHT = 30  # of the "carmen Sticky Notes" picture on the top bar, at 100 %


def header_pixmap(ground: str, height: int, ratio: float = 1.0) -> QPixmap:
    """The "carmen Sticky Notes" picture (the Carmen logo with the program name), `height`
    pixels high on screen. ground is "teal" (white letters, for the top bar) or "light"
    (teal letters, for white panels). The pictures were drawn from the logo's outlines
    at the usual heights (tools/make_header.py); the next larger one is scaled down for
    any other height. An empty picture when the files are missing."""
    folder = _assets_dir() / "logo"
    stem = f"carmen-sticky-notes-header-on-{ground}"
    want = max(1, round(height * ratio))
    sizes = sorted(int(f.stem.rsplit("-h", 1)[1]) for f in folder.glob(f"{stem}-h*.png"))
    larger = [h for h in sizes if h >= want]
    source = folder / (f"{stem}-h{larger[0]}.png" if larger else f"{stem}-1200w.png")
    picture = QPixmap(str(source))
    if picture.isNull():
        return picture
    if picture.height() != want:
        picture = picture.scaledToHeight(want, Qt.SmoothTransformation)
    picture.setDevicePixelRatio(ratio)
    return picture


def asset_url(name) -> str:
    """The path of a packed picture, written the way a Qt style sheet wants it."""
    return (_assets_dir() / name).as_posix()


def _pen(color, width):
    pen = QPen(QColor(color), width)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _line(p, x1, y1, x2, y2):
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _polyline(points, closed=False):
    path = QPainterPath(QPointF(*points[0]))
    for x, y in points[1:]:
        path.lineTo(x, y)
    if closed:
        path.closeSubpath()
    return path


# Every icon is drawn on a 24 x 24 grid.
def _pin(p, color, filled):
    """A push pin. Filled and upright = pinned. Outline and tilted = not pinned."""
    if not filled:
        p.translate(12, 12)
        p.rotate(40)
        p.translate(-12, -12)
    shape = QPainterPath()
    shape.addRoundedRect(QRectF(7.5, 3, 9, 3), 1.2, 1.2)  # head
    shape.addPath(_polyline([(9.2, 6), (14.8, 6), (15.6, 11.5), (8.4, 11.5)], closed=True))  # body
    shape.addRoundedRect(QRectF(5.5, 11.5, 13, 2.8), 1.2, 1.2)  # collar
    shape = shape.simplified()
    if filled:
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawPath(shape)
    else:
        p.setPen(_pen(color, 1.5))
        p.setBrush(Qt.NoBrush)
        p.drawPath(shape)
    p.setPen(_pen(color, 1.9))
    _line(p, 12, 14.8, 12, 21.2)  # needle


def _pin_on(p, color):
    _pin(p, color, True)


def _pin_off(p, color):
    _pin(p, color, False)


def _bin(p, color):
    p.setPen(_pen(color, 1.7))
    p.setBrush(Qt.NoBrush)
    _line(p, 4.5, 7, 19.5, 7)  # lid
    p.drawPath(_polyline([(9.5, 7), (9.5, 4.4), (14.5, 4.4), (14.5, 7)]))  # handle
    p.drawPath(_polyline([(6.4, 7), (7.4, 20), (16.6, 20), (17.6, 7)]))  # body
    _line(p, 10.3, 10.6, 10.3, 16.4)
    _line(p, 13.7, 10.6, 13.7, 16.4)


def _gear(p, color):
    teeth, outer, root, hole = 8, 10.0, 7.3, 3.3
    points = []
    for i in range(teeth):
        mid = 360.0 / teeth * i
        for angle, radius in ((mid - 15, root), (mid - 9, outer), (mid + 9, outer), (mid + 15, root)):
            rad = math.radians(angle)
            points.append((12 + radius * math.cos(rad), 12 + radius * math.sin(rad)))
    path = _polyline(points, closed=True)
    path.addEllipse(QPointF(12, 12), hole, hole)
    path.setFillRule(Qt.OddEvenFill)
    p.setPen(_pen(color, 0.8))
    p.setBrush(QColor(color))
    p.drawPath(path)


def _plus(p, color):
    p.setPen(_pen(color, 2.1))
    _line(p, 12, 5.5, 12, 18.5)
    _line(p, 5.5, 12, 18.5, 12)


def _close(p, color):
    p.setPen(_pen(color, 2.0))
    _line(p, 6.5, 6.5, 17.5, 17.5)
    _line(p, 17.5, 6.5, 6.5, 17.5)


def _list(p, color):
    for y in (7, 12, 17):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(QPointF(5.2, y), 1.4, 1.4)
        p.setPen(_pen(color, 1.9))
        _line(p, 9.3, y, 19.5, y)


def _colours(p, color):
    """Four small colour squares: the button that changes the paper colour."""
    p.setPen(_pen(color, 1.1))
    for x, y, fill in ((4, 4, "#F5E27A"), (13, 4, "#A9D98E"), (4, 13, "#EFA9C4"), (13, 13, "#93C2E4")):
        p.setBrush(QColor(fill))
        p.drawRoundedRect(QRectF(x, y, 7, 7), 1.6, 1.6)


def _chevron(p, color):
    p.setPen(_pen(color, 2.0))
    p.setBrush(Qt.NoBrush)
    p.drawPath(_polyline([(7, 10), (12, 15), (17, 10)]))


def _book(p, color):
    p.setPen(_pen(color, 1.6))
    p.setBrush(Qt.NoBrush)
    p.drawPath(_polyline([(12, 6.5), (9.5, 5), (4, 5), (4, 18), (9.5, 18), (12, 19.5)]))
    p.drawPath(_polyline([(12, 6.5), (14.5, 5), (20, 5), (20, 18), (14.5, 18), (12, 19.5)]))
    _line(p, 12, 6.5, 12, 19.5)


def _search(p, color):
    p.setPen(_pen(color, 2.0))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(10.5, 10.5), 6, 6)
    _line(p, 15, 15, 20, 20)


def _sticky(p, color):
    """A small window lifted out of a bigger one: open the note as a sticky note."""
    p.setPen(_pen(color, 1.7))
    p.setBrush(Qt.NoBrush)
    p.drawPath(_polyline([(11, 5), (4.5, 5), (4.5, 19.5), (19, 19.5), (19, 13)]))
    _line(p, 11.5, 12.5, 19.5, 4.5)
    p.drawPath(_polyline([(14, 4.5), (19.5, 4.5), (19.5, 10)]))


def _dock(p, color):
    """The arrow the other way: bring a sticky note back into the main window."""
    p.setPen(_pen(color, 1.7))
    p.setBrush(Qt.NoBrush)
    p.drawPath(_polyline([(11, 5), (4.5, 5), (4.5, 19.5), (19, 19.5), (19, 13)]))
    _line(p, 11.5, 12.5, 19.5, 4.5)
    p.drawPath(_polyline([(11.5, 7), (11.5, 12.5), (17, 12.5)]))


def _download(p, color):
    p.setPen(_pen(color, 1.8))
    p.setBrush(Qt.NoBrush)
    _line(p, 12, 4.5, 12, 14.5)
    p.drawPath(_polyline([(7.5, 10.5), (12, 15), (16.5, 10.5)]))
    p.drawPath(_polyline([(4.5, 16), (4.5, 19.5), (19.5, 19.5), (19.5, 16)]))


def _message(p, color):
    p.setPen(_pen(color, 1.6))
    p.setBrush(Qt.NoBrush)
    p.drawPath(
        _polyline([(4, 5), (20, 5), (20, 16), (11, 16), (7, 20), (7, 16), (4, 16)], closed=True)
    )
    _line(p, 8, 9, 16, 9)
    _line(p, 8, 12.3, 13.5, 12.3)


def _info(p, color):
    p.setPen(_pen(color, 1.6))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(12, 12), 8.2, 8.2)
    p.setPen(_pen(color, 2.0))
    _line(p, 12, 11.3, 12, 16.5)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QPointF(12, 7.8), 1.3, 1.3)


_DRAW = {
    "pin_on": _pin_on,
    "pin_off": _pin_off,
    "bin": _bin,
    "gear": _gear,
    "plus": _plus,
    "close": _close,
    "list": _list,
    "colours": _colours,
    "chevron": _chevron,
    "book": _book,
    "search": _search,
    "sticky": _sticky,
    "dock": _dock,
    "download": _download,
    "message": _message,
    "info": _info,
}

NAMES = tuple(_DRAW)


def pixmap(name, color, size=24) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(size / 24.0, size / 24.0)
    _DRAW[name](painter, color)
    painter.end()
    return pm


_icons = {}


def icon(name, color) -> QIcon:
    """The named icon in one colour, with pictures for every common screen scale.
    Each one is drawn once and kept."""
    key = (name, color)
    result = _icons.get(key)
    if result is None:
        result = QIcon()
        for size in _PIXEL_SIZES:
            result.addPixmap(pixmap(name, color, size))
        _icons[key] = result
    return result


def swatch(fill, border, size=16) -> QIcon:
    """A small rounded square in a paper colour, for the colour menu."""
    result = QIcon()
    for px in (size, size * 2):
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(border), max(1.0, px / 16.0)))
        painter.setBrush(QColor(fill))
        inset = px / 16.0
        painter.drawRoundedRect(QRectF(inset, inset, px - 2 * inset, px - 2 * inset), px / 5.0, px / 5.0)
        painter.end()
        result.addPixmap(pm)
    return result
