"""Draws every small icon on one sheet, to look at them. python tools\\icon_sheet.py <out.png>"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPixmap  # noqa: E402

from stickynotes import icons, theme  # noqa: E402

app = QGuiApplication(sys.argv)
sizes = (18, 24, 72)
names = icons.NAMES
sheet = QPixmap(40 + len(names) * 84, 2 * (sum(sizes) + 60))
painter = QPainter(sheet)
for row, t in enumerate((theme.DAY, theme.NIGHT)):
    top = row * (sum(sizes) + 60)
    painter.fillRect(0, top, sheet.width(), sum(sizes) + 60, QColor(t["surface"]))
    for col, name in enumerate(names):
        y = top + 12
        for size in sizes:
            painter.drawPixmap(24 + col * 84, y, icons.pixmap(name, t["text"], size))
            y += size + 12
painter.end()
sheet.save(sys.argv[1])
print("sheet:", sys.argv[1])
