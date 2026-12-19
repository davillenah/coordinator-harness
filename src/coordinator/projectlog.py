"""The log of a project, safe for several sessions at once (CHG-052).

    add(project, kind, title, body, closes)  -> the path of a new entry, one file each
    entries(project)                         -> every entry, oldest first
    pending(project)                         -> the items still waiting for the user

Two sessions numbering ``E-152`` at the same time wrote two entries with one identifier. Here each entry is a file of
its own in ``<project>/log/``, named by its identifier: the kind and the date and time to the second, created with an
exclusive open, so a second session in the same second gets the next suffix and nothing is ever overwritten or merged.
A pending item stays open until an entry names it in ``closes``.
"""
import datetime
import re
from pathlib import Path

from coordinator.registry import CoordinatorError

FOLDER = "log"
KINDS = {"error": "E", "decision": "D", "request": "R", "pending": "P", "note": "N"}
HEAD = re.compile(r"^(?P<id>[A-Z]-\d{8}-\d{6}(?:-\d+)?) \| (?P<kind>\w+) \| (?P<title>.*)$")


def _identifier(kind, now, attempt):
    base = f"{KINDS[kind]}-{now:%Y%m%d-%H%M%S}"
    return base if attempt == 0 else f"{base}-{attempt + 1}"


def add(project, kind, title, body="", closes=(), now=None):
    """Write a new entry; its identifier is free by construction (exclusive creation)."""
    if kind not in KINDS:
        raise CoordinatorError(f"log: the kind is one of {', '.join(KINDS)}")
    if not title.strip() or "\n" in title:
        raise CoordinatorError("log: the title is one line of text")
    folder = Path(project) / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    now = now or datetime.datetime.now()
    lines = [f"closes: {', '.join(closes)}"] if closes else []
    for attempt in range(100):
        identifier = _identifier(kind, now, attempt)
        try:
            with open(folder / f"{identifier}.md", "x", encoding="utf-8", newline="\n") as handle:
                handle.write("\n".join([f"{identifier} | {kind} | {title.strip()}", *lines, "", body.strip(), ""]))
            return folder / f"{identifier}.md"
        except FileExistsError:
            continue
    raise CoordinatorError("log: no free identifier in this second")


def _read(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    head = HEAD.match(lines[0]) if lines else None
    if not head:
        return None
    closes = [x.strip() for line in lines[1:3] if line.startswith("closes:") for x in line[7:].split(",") if x.strip()]
    body = "\n".join(lines[2 if closes else 1:]).strip()
    return dict(id=head["id"], kind=head["kind"], title=head["title"], closes=closes, body=body)


def entries(project):
    """Every entry of the log, oldest first."""
    folder = Path(project) / FOLDER
    found = [e for e in (_read(p) for p in folder.glob("*.md")) if e] if folder.is_dir() else []
    return sorted(found, key=_when)


def _when(entry):
    """Date and time, then the suffix of a second session in the same second: the kind letter does not count."""
    parts = entry["id"].split("-")
    return parts[1], parts[2], int(parts[3]) if len(parts) > 3 else 1


def pending(project):
    """The pending items no entry has closed yet: the list for the user at the end of each batch of work."""
    found = entries(project)
    closed = {c for e in found for c in e["closes"]}
    return [e for e in found if e["kind"] == "pending" and e["id"] not in closed]
