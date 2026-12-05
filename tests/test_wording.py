"""Words the app, the scripts and the README must not use, and words they must use.
Run with `python tests/test_wording.py` (no Qt needed)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = sorted(
    [ROOT / "main.py", ROOT / "README.md", *ROOT.glob("*.ps1"), *(ROOT / "stickynotes").glob("*.py"),
     *(ROOT / "tools").glob("*.py")]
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
check(readme.startswith("# Kantan Notes"), "the README is for Kantan Notes")
check("called Simple Sticky Notes before" in readme, "the README says the old name")
for line in (
    "GPLv3",
    "You may read, build, change and share this code.",
    "you must publish your source code under the same licence and keep the copyright notice",
    "Versions before 2.0.0 were under the MIT licence, and those copies stay under it.",
    "The name Kantan Notes and the icon are not covered by the licence.",
    "A changed version must use its own name and icon.",
    "## For seafarers and office use",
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
check('--name "Kantan Notes"' in texts[ROOT / "build-exe.ps1"] and "assets\\app.ico;assets" in texts[ROOT / "build-exe.ps1"],
      "the build makes Kantan Notes.exe and packs the icon")
check("hello@captainmunar.com" in source and "https://captainmunar.com" in source, "the contact details are the public ones")

print(f"wording: {checks} checks passed")
sys.exit(0)
