"""Makes assets/app-icon-512.png and assets/app.ico from assets/app-icon.svg.

Run on Windows from the repo root:  python tools\\make_icon.py
Needs PySide6 (for the SVG) and Pillow (for the .ico)."""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image  # noqa: E402
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QGuiApplication, QImage, QPainter  # noqa: E402
from PySide6.QtSvg import QSvgRenderer  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / "assets"
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]


def main():
    app = QGuiApplication(sys.argv)  # noqa: F841
    renderer = QSvgRenderer(str(ASSETS / "app-icon.svg"))
    image = QImage(1024, 1024, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    renderer.render(painter)
    painter.end()
    big = ASSETS / "app-icon-1024.tmp.png"
    image.save(str(big))

    master = Image.open(big).convert("RGBA")
    master.resize((512, 512), Image.LANCZOS).save(ASSETS / "app-icon-512.png")
    # Each size is scaled down from the big picture, so the small ones stay sharp.
    frames = [master.resize((s, s), Image.LANCZOS) for s in ICO_SIZES]
    frames[-1].save(ASSETS / "app.ico", format="ICO", append_images=frames[:-1],
                    sizes=[(s, s) for s in ICO_SIZES])
    master.close()
    big.unlink()
    for s in (32, 16):
        if "--preview" in sys.argv:
            out = Path(sys.argv[sys.argv.index("--preview") + 1])
            out.mkdir(parents=True, exist_ok=True)
            frames[ICO_SIZES.index(s)].save(out / f"icon-{s}.png")
            frames[ICO_SIZES.index(s)].resize((s * 8, s * 8), Image.NEAREST).save(out / f"icon-{s}-x8.png")
    print("icon written, sizes:", sorted(Image.open(ASSETS / "app.ico").ico.sizes()))

if __name__ == "__main__":
    main()
