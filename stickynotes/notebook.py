"""The list of notes as the main window shows it: the plain text of a note, its
title, the order (pinned first, then last changed) and the search.

This file is free of Qt, so it is fast to load and can be tested without a screen."""

import time
import unicodedata

EMPTY_TITLE = "(empty note)"
TITLE_MAX = 80
SNIPPET_MAX = 140


def html_to_text(html) -> str:
    """The words of a saved note without its formatting, one line for each paragraph."""
    if not html:
        return ""
    from html.parser import HTMLParser  # only needed for notes saved by an older version

    class _Words(HTMLParser):
        skipped = {"style", "script", "head", "title"}

        def __init__(self):
            super().__init__()
            self.parts = []
            self.depth = 0

        def handle_starttag(self, tag, attrs):
            if tag in self.skipped:
                self.depth += 1
            elif tag == "br":
                self.parts.append("\n")

        def handle_endtag(self, tag):
            if tag in self.skipped and self.depth > 0:
                self.depth -= 1
            elif tag in ("p", "li", "div"):
                self.parts.append("\n")

        def handle_data(self, data):
            if self.depth == 0:
                self.parts.append(data)

    parser = _Words()
    try:
        parser.feed(html)
        parser.close()
    except Exception:
        return ""
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    return "\n".join(lines).strip()


def note_text(note) -> str:
    """The plain text of a note. Notes saved from 2.1.0 on carry it ("text"); for an
    older note it is read out of the saved HTML once and kept in the note."""
    text = note.get("text")
    if not isinstance(text, str):
        text = html_to_text(note.get("html", ""))
        note["text"] = text
    return text


def _cut(text, limit):
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def title_and_snippet(text):
    """The first line with words is the title. The rest, on one line, is shown under it."""
    lines = [" ".join(line.split()) for line in (text or "").splitlines()]
    lines = [line for line in lines if line]
    if not lines:
        return EMPTY_TITLE, ""
    return _cut(lines[0], TITLE_MAX), _cut(" ".join(lines[1:]), SNIPPET_MAX)


def sort_notes(notes):
    """Pinned notes first, then the note changed last. Notes of the same time keep their order."""
    return sorted(notes, key=lambda n: (0 if n.get("pinned") else 1, -float(n.get("updated_at") or 0)))


def fold(text) -> str:
    """Text as the search sees it: small letters and no accents, so that PENA
    finds Peña and peña finds PENA."""
    decomposed = unicodedata.normalize("NFKD", str(text).casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def find_places(text, word):
    """Where `word` stands in `text`, as the search sees it (see fold): a list of
    (start, end) places in `text`."""
    target = fold(word)
    if not target:
        return []
    folded, origin = [], []
    for i, ch in enumerate(text):
        part = fold(ch)
        folded.append(part)
        origin.extend([i] * len(part))
    folded = "".join(folded)
    places, at = [], folded.find(target)
    while at >= 0:
        places.append((origin[at], origin[at + len(target) - 1] + 1))
        at = folded.find(target, at + len(target))
    return places


def search_notes(notes, query):
    """The notes that hold every word of `query`, in the title or in the text.
    Capital and small letters count as the same, and so do letters with and
    without accents. An empty search gives every note."""
    words = fold(query or "").split()
    if not words:
        return list(notes)
    found = []
    for note in notes:
        text = fold(note_text(note))
        if all(word in text for word in words):
            found.append(note)
    return found


def visible_notes(notes, query=""):
    """What the list shows: the search first, then the order."""
    return sort_notes(search_notes(notes, query))


def when_text(stamp, now=None) -> str:
    """Short time for a row: the hour for today, the day for this year, else the full date."""
    try:
        then = time.localtime(float(stamp))
    except (TypeError, ValueError, OverflowError, OSError):
        return ""
    today = time.localtime(now if now is not None else time.time())
    if (then.tm_year, then.tm_yday) == (today.tm_year, today.tm_yday):
        return time.strftime("%H:%M", then)
    if then.tm_year == today.tm_year:
        return time.strftime("%d %b", then)
    return time.strftime("%d %b %Y", then)


def changed_text(stamp) -> str:
    try:
        return "Changed " + time.strftime("%d %b %Y, %H:%M", time.localtime(float(stamp)))
    except (TypeError, ValueError, OverflowError, OSError):
        return ""
