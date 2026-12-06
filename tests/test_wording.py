"""Words the app, the scripts and the README must not use, and words they must use.
Run with `python tests/test_wording.py` (no Qt needed)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
FILES = sorted(
    [ROOT / "main.py", ROOT / "README.md", ROOT / "installer.iss", ROOT / "MunarNotes.spec", *ROOT.glob("*.ps1"),
     *(ROOT / "stickynotes").glob("*.py"), *(ROOT / "tools").glob("*.py")]
)
# Lower case. Put together from parts so this file does not hold the words itself.
FORBIDDEN = [
    "g" + "mail", "gum" + "road", "pract" + "ical", "seam" + "less", "rob" + "ust", "lever" + "age", "del" + "ve",
    "compre" + "hensive", "emp" + "ower", "fo" + "ss", "hell " + "yeah", "bit" + "defender", "—", "❤",
]
checks = 0


def check(cond, what):
    global checks
    assert cond, what
    checks += 1


texts = {path: path.read_text(encoding="utf-8") for path in FILES}
for word in FORBIDDEN:
    hits = [path.name for path, text in texts.items() if word in text.lower()]
    check(not hits, f"{word!r} must not be in {hits}")

emoji = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
hits = [path.name for path, text in texts.items() if emoji.search(text)]
check(not hits, f"no emoji or picture signs in {hits}")

source = "\n".join(text for path, text in texts.items() if path.suffix == ".py")
check('"Simple Sticky Notes"' in texts[ROOT / "stickynotes" / "storage.py"], "the old folder name is known, for the copy")
shown_old = [path.name for path, text in texts.items()
             if "Simple Sticky Notes" in text and path.name not in ("storage.py", "README.md", "remove-desktop-shortcut.ps1")]
check(not shown_old, f"the old name is shown nowhere else: {shown_old}")

readme = texts[ROOT / "README.md"]
check(readme.startswith("# Munar Notes"), "the README is for Munar Notes")
check("called Simple Sticky Notes before" in readme, "the README says the old name")
for line in (
    "GPLv3",
    "You may read, build, change and share this code.",
    "you must publish your source code under the same licence and keep the copyright notice",
    "Versions before 2.0.0 were under the MIT licence, and those copies stay under it.",
    "The name Munar Notes and the icon are not covered by the licence.",
    "A changed version must use its own name and icon.",
    "## For seafarers, students and office use",
    "### Install it",
    "### Keys",
    "| Ctrl+N | New note |",
    "| Ctrl+F | Search |",
    "| Ctrl+Tab | Next note |",
    "| Ctrl+W | Close the window |",
    "MunarNotesSetup.exe",
    "%LOCALAPPDATA%\\Munar Notes\\notes_data.json",
    "Keywords: ",
    "## Download",
    "## For developers",
    "## Licence",
    "releases/latest",
):
    check(line in readme, f"README has: {line}")

licence = (ROOT / "LICENSE").read_text(encoding="utf-8")
check("GNU GENERAL PUBLIC LICENSE" in licence and "Version 3, 29 June 2007" in licence and len(licence) > 30000,
      "LICENSE is the full GPLv3 text")
check("MIT License" not in licence, "LICENSE is not the MIT text any more")
build = texts[ROOT / "build-exe.ps1"]
spec = texts[ROOT / "MunarNotes.spec"]
iss = texts[ROOT / "installer.iss"]
check("MunarNotes.spec" in build and "installer.iss" in build and "--onefile" not in build,
      "the build makes the program folder and the installer, not one big file")
check('name="MunarNotes"' in spec and "COLLECT(" in spec and '"assets/app.ico"' in spec and '"assets/fonts"' in spec
      and "chevron-dark.png" in spec and "chevron-light.png" in spec, "the folder build packs the icon, the fonts and the arrows")
check(all(part in spec for part in ("QtWebEngine", "QtQml", "QtQuick", "Qt3D", "QtMultimedia", "/translations/",
                                    "opengl32sw.dll")), "parts of Qt the app does not use are left out")
for line in (
    "AppName=Munar Notes",
    "AppVersion=2.2.0",
    "AppPublisher=John Winsome Munar",
    "AppPublisherURL=https://captainmunar.com",
    "DefaultDirName={autopf}\\Munar Notes",
    "OutputBaseFilename=MunarNotesSetup",
    "PrivilegesRequired=admin",
    "DisableDirPage=no",
    'Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"',
    'Name: "{autodesktop}\\Munar Notes"; Filename: "{app}\\MunarNotes.exe"',
    "AppMutex=MunarNotes.Running,KantanNotes.Running",
    "UsePreviousGroup=no",
    'Name: "{group}\\Munar Notes"; Filename: "{app}\\MunarNotes.exe"',
    'Type: files; Name: "{autodesktop}\\Kantan Notes.lnk"',
):
    check(line in iss, f"installer.iss has: {line}")
app_id = re.search(r"^AppId=\{\{([0-9A-F-]{36})\}$", iss, re.M)
check(app_id is not None and app_id.group(1) == "B521AA0F-45BC-466C-924E-73EA27DF0772",
      "the AppId of the installer is the one made for 2.1.0 and must never change, also with the new name")
check("2F1E7E2A-6C6B-4B0A-9B2C-9C6E2E9F6B10" not in iss, "it is not the AppId of the PDF program")
check("LOCALAPPDATA" in iss and "UninstallDelete" not in iss, "the installer and the uninstaller leave the notes alone")
check('RUNNING_NAME = "MunarNotes.Running"' in texts[ROOT / "stickynotes" / "knock.py"],
      "the running program holds the name the installer asks for")
from stickynotes import __version__  # noqa: E402

check(__version__ == "2.2.0", "the version is 2.2.0")
check('StringStruct("FileDescription", "Munar Notes")' in spec and 'StringStruct("ProductName", "Munar Notes")' in spec
      and "version=FILE_DETAILS" in spec and "stickynotes/__init__.py" in spec,
      "the file details of the exe say Munar Notes and take the version from the app")

# ----- 2.2.0: the name is Munar Notes. The name before is only where the carry-over needs it. -----
old_name = "Kan" + "tan"
storage_text = texts[ROOT / "stickynotes" / "storage.py"]
check('DATA_FOLDER = "Munar Notes"' in storage_text
      and f'OLD_DATA_FOLDERS = ("{old_name} Notes", "Simple Sticky Notes", "Trozovka Notes")' in storage_text,
      "the notes folder is Munar Notes and the three older folders are known, newest first")
everything = dict(texts)
for extra in [ROOT / ".gitignore", ROOT / "requirements.txt", ROOT / "assets" / "app-icon.svg", *(ROOT / "tests").glob("*.py")]:
    everything[extra] = extra.read_text(encoding="utf-8")
allowed = {"storage.py", "installer.iss", "README.md", "test_storage_safety.py", "test_wording.py"}
left = sorted(path.name for path, text in everything.items() if old_name.lower() in text.lower() and path.name not in allowed)
check(not left, f"the name before is in no other file: {left}")
check(readme.lower().count(old_name.lower()) == 1 and f"had the name {old_name} Notes" in readme,
      "the README says the name before once, for those who come from it")
shown = [line for line in iss.splitlines() if old_name in line and not line.lstrip().startswith((";", "Type: ", "AppMutex="))]
check(not shown, f"the installer shows the name before nowhere: {shown}")
names = [path.name.lower() for path in ROOT.rglob("*") if ".git" not in path.parts]
check(not [name for name in names if old_name.lower() in name], "no file of the repo has the name before")
from stickynotes import APP_NAME, knock  # noqa: E402

check(APP_NAME == "Munar Notes" and knock.RUNNING_NAME == "MunarNotes.Running"
      and knock.server_name("x").startswith("munar-notes-"), "the app and its running names are Munar Notes")
check('VERSIONS_KEY = "munar-notes"' in texts[ROOT / "stickynotes" / "update_check.py"]
      and 'SOURCE_URL = "https://github.com/Trozovka/munar-notes"' in texts[ROOT / "stickynotes" / "panels.py"]
      and "github.com/Trozovka/munar-notes" in readme, "updates are asked under munar-notes and the source link is the new one")
check("Trozovka Notes" not in source.replace(storage_text, "") and "Trozovka Notes" not in readme,
      "the oldest name is only in the carry-over")
check("Day / Night" not in source and "night" not in texts[ROOT / "stickynotes" / "theme.py"].lower()
      and "day and night" not in readme.lower() and "Day / Night" not in readme, "nothing is left of the day and night look")
check("Carmen" not in source + readme, "no other family name or logo is used")
check("hello@captainmunar.com" in source and "https://captainmunar.com" in source, "the contact details are the public ones")

print(f"wording: {checks} checks passed")
sys.exit(0)
