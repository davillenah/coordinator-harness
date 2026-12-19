"""The delivery check of a project (CHG-051): one command, before a revision goes to the client.

    findings(project, job, words)   -> [Finding]: what the coordinator itself finds in a job folder
    forbidden_words(project)        -> the words the project says must never reach the client

The coordinator checks what no single discipline owns: documents still held open (CHG-050), external references
left in the drawings of the job (a deliverable is bound, never a link to another file) and words the project forbids in
anything delivered (the names of makers, of the client's suppliers or of a working title), in text files, drawings
and office documents. What belongs to a discipline (overlapping texts, parts on top of each other, the calculations
checked again, the load of each source) is checked by its own harness, through its `delivery-check` command.
"""
import json
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

from coordinator import locks, projects

KEY = "delivery_check"
TEXT = {".dxf", ".md", ".txt", ".csv", ".json", ".svg", ".html", ".xml", ".ifc"}
OFFICE = {".docx", ".xlsx", ".pptx"}
XREF = 4  # bit of the flags (group 70) of a BLOCK that is an external reference


@dataclass(frozen=True)
class Finding:
    check: str  # "open", "xref" or "word"
    path: Path
    detail: str


def forbidden_words(project):
    """The words declared in ``project.json`` under ``delivery_check.forbidden_words`` (none by default)."""
    meta = Path(project) / projects.PROJECT_FILE
    data = json.loads(meta.read_text(encoding="utf-8")) if meta.is_file() else {}
    return [w for w in data.get(KEY, {}).get("forbidden_words", []) if w.strip()]


def _files(folder):
    for path in sorted(Path(folder).rglob("*")):
        if path.is_file() and not set(path.parts) & locks.SKIPPED:
            yield path


def _text(path):
    """The text of a deliverable that can hold words, or "" (an office document is read from its XML parts)."""
    suffix = path.suffix.lower()
    if suffix in TEXT:
        return path.read_bytes().decode("utf-8", errors="replace")
    if suffix in OFFICE:
        try:
            with zipfile.ZipFile(path) as box:
                return "\n".join(box.read(n).decode("utf-8", errors="replace") for n in box.namelist() if n.endswith(".xml"))
        except zipfile.BadZipFile:
            return ""
    return ""


def xrefs(text):
    """The names of the blocks of a DXF that are external references."""
    lines = [line.strip() for line in text.splitlines()]
    pairs = list(zip(lines[0::2], lines[1::2]))
    found, block = [], None
    for code, value in pairs:
        if code == "0":
            block = {} if value == "BLOCK" else None
        elif block is not None and code in ("2", "70"):
            block[code] = value
            if "2" in block and "70" in block:
                if int(block["70"] or 0) & XREF:
                    found.append(block["2"])
                block = None
    return found


def _words(text, words):
    return [w for w in words if re.search(rf"(?<![\w]){re.escape(w)}(?![\w])", text, re.IGNORECASE)]


def findings(project, job, words):
    """Every finding of the coordinator in the job of one language, in path order."""
    found = [Finding("open", lock.document, f"held open (marker {lock.marker.name})") for lock in locks.locked_files([project, job])]
    if not Path(job).is_dir():
        return found
    for path in _files(job):
        text = _text(path)
        if path.suffix.lower() == ".dxf":
            found += [Finding("xref", path, f"external reference {name} left in the drawing: bind it") for name in xrefs(text)]
        found += [Finding("word", path, f"forbidden word {w!r}") for w in _words(text, words)]
    return found


def describe(found):
    return "\n".join(f"- {f.check}: {f.path}: {f.detail}" for f in found)
