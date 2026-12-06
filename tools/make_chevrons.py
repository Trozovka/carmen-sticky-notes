"""Makes the two small arrows of the letter-size list (dark for light papers, light for the
charcoal paper) from the app's own drawn icon. Run after a change to the chevron in icons.py:

    python tools\\make_chevrons.py
"""
import os
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication  # noqa: E402

from stickynotes import icons  # noqa: E402

app = QApplication(sys.argv)
for name, color in (("chevron-dark.png", "#1F2A30"), ("chevron-light.png", "#F2F2F2")):
    target = ROOT / "assets" / name
    assert icons.pixmap("chevron", color, 48).save(str(target)), name
    print("made:", target)
