# PyInstaller build of Carmen Sticky Notes as a folder (not one big file).
#
# A one-file exe unpacks itself into a temporary folder on every start, which
# took seconds. The folder build starts at once; installer.iss wraps the folder
# into CarmenStickyNotesSetup.exe.
#
#     python -m PyInstaller --noconfirm --clean CarmenStickyNotes.spec
#
# Result: dist\CarmenStickyNotes\CarmenStickyNotes.exe (with the folder _internal beside it).

import re
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

# The version is written in one place only, stickynotes\__init__.py.
VERSION = re.search(r'__version__ = "([0-9.]+)"', Path("stickynotes/__init__.py").read_text(encoding="utf-8")).group(1)
NUMBERS = tuple(int(part) for part in VERSION.split(".")) + (0,)
# What Windows shows under Properties, Details of CarmenStickyNotes.exe.
FILE_DETAILS = VSVersionInfo(
    ffi=FixedFileInfo(filevers=NUMBERS, prodvers=NUMBERS),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "John Winsome Munar"),
            StringStruct("FileDescription", "Carmen Sticky Notes"),
            StringStruct("FileVersion", VERSION),
            StringStruct("InternalName", "CarmenStickyNotes"),
            StringStruct("LegalCopyright", "Copyright (C) 2026 John Winsome Munar. GPLv3."),
            StringStruct("OriginalFilename", "CarmenStickyNotes.exe"),
            StringStruct("ProductName", "Carmen Sticky Notes"),
            StringStruct("ProductVersion", VERSION),
        ])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])]),
    ],
)

# Parts of Python the app never loads.
EXCLUDED_MODULES = [
    "tkinter", "unittest", "pydoc", "doctest", "sqlite3", "lib2to3", "test", "pdb",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets", "PySide6.QtQuickControls2",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick", "PySide6.QtWebChannel",
    "PySide6.QtWebSockets", "PySide6.QtWebView", "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic", "PySide6.Qt3DAnimation", "PySide6.Qt3DExtras", "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets", "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets", "PySide6.QtPdf",
    "PySide6.QtPdfWidgets", "PySide6.QtSvg", "PySide6.QtSvgWidgets", "PySide6.QtSql", "PySide6.QtTest",
    "PySide6.QtXml", "PySide6.QtDBus", "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtDesigner",
    "PySide6.QtHelp", "PySide6.QtPrintSupport", "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtPositioning",
    "PySide6.QtLocation", "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtSerialBus",
    "PySide6.QtTextToSpeech", "PySide6.QtRemoteObjects", "PySide6.QtScxml", "PySide6.QtStateMachine",
    "PySide6.QtConcurrent", "PySide6.QtUiTools", "PySide6.QtSpatialAudio", "PySide6.QtHttpServer",
    "PySide6.QtNetworkAuth", "PySide6.QtGraphs", "PySide6.QtGraphsWidgets", "PySide6.QtVirtualKeyboard",
]

# Files of Qt the app never uses. The app needs: Qt6Core, Qt6Gui, Qt6Widgets,
# Qt6Network (one copy only), the "windows" platform plugin and the .ico reader.
UNUSED_QT = (
    "opengl32sw.dll", "d3dcompiler_47.dll", "qt6pdf", "qt6svg", "qt6qml", "qt6quick", "qt6opengl",
    "qt6virtualkeyboard", "qt6dbus", "qt6test", "qt6sql", "qt6xml", "qt6printsupport", "qt6concurrent",
    "qt6multimedia", "qt6webengine", "qt6designer", "qt6charts", "qt6shadertools", "qt6labs",
    "/translations/", "/plugins/tls/", "/plugins/networkinformation/", "/plugins/generic/",
    "/plugins/platforminputcontexts/", "/plugins/iconengines/", "/plugins/styles/", "/plugins/sqldrivers/",
    "/plugins/multimedia/", "/plugins/qmltooling/", "/plugins/position/", "/plugins/sensors/",
    "/plugins/platforms/qminimal", "/plugins/platforms/qoffscreen", "/plugins/platforms/qdirect2d",
    "/plugins/imageformats/qgif", "/plugins/imageformats/qicns", "/plugins/imageformats/qjpeg",
    "/plugins/imageformats/qpdf", "/plugins/imageformats/qsvg", "/plugins/imageformats/qtga",
    "/plugins/imageformats/qtiff", "/plugins/imageformats/qwbmp", "/plugins/imageformats/qwebp",
)


def wanted(entry):
    name = entry[0].replace("\\", "/").lower()
    return not any(part in "/" + name for part in UNUSED_QT)


a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("assets/fonts", "assets/fonts"),
        ("assets/carmen.ico", "assets"),
        ("assets/carmen-icon-512.png", "assets"),
        ("assets/logo/carmen-sticky-notes-header-on-teal-*.png", "assets/logo"),
        ("assets/logo/carmen-sticky-notes-header-on-light-*.png", "assets/logo"),
        ("assets/chevron-dark.png", "assets"),
        ("assets/chevron-light.png", "assets"),
    ],
    hiddenimports=[],
    excludes=EXCLUDED_MODULES,
    noarchive=False,
)
# PyInstaller adds two start-up scripts of its own that run before main.py. One
# loads all of QtCore, the other loads "inspect" and reads a zip file. Together
# they took about 0.3 s on every start, also on a second start that only hands
# over to the running copy. The app does not need them: PySide6 finds its own
# files by itself, and main.py sets the plugin folder (see _qt_plugins there).
a.scripts = [entry for entry in a.scripts if entry[0] not in ("pyi_rth_pyside6", "pyi_rth_inspect")]
a.binaries = [entry for entry in a.binaries if wanted(entry)]
a.datas = [entry for entry in a.datas if wanted(entry)]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CarmenStickyNotes",
    console=False,
    icon="assets/carmen.ico",
    version=FILE_DETAILS,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="CarmenStickyNotes")
