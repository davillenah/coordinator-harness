"""Files held open by an office or CAD program, found by the lock files those programs leave beside them (CHG-050).

    locked_files(folders)  -> [Lock]: every document of the folders (and below) that a program holds open

A chain that writes into a document held open stops half way, with some disciplines written and others not. The
programs leave a marker while a document is open: the office suites ``~$name`` (Word, Excel, PowerPoint) or
``.~lock.name#`` (LibreOffice), the CAD programs ``name.dwl`` and ``name.dwl2``. A marker left by a program that
closed badly holds the document too, until it is deleted.
"""
from dataclasses import dataclass
from pathlib import Path

SKIPPED = {".git", "node_modules", "__pycache__"}


@dataclass(frozen=True)
class Lock:
    document: Path  # the document held open (it may be only partly named for an office marker)
    marker: Path
    program: str  # "office" or "cad"


def _lock(path):
    """The Lock a marker file stands for, or None when the file is no marker."""
    name = path.name
    if name.startswith("~$") and len(name) > 2:
        return Lock(path.with_name(name[2:]), path, "office")
    if name.startswith(".~lock.") and name.endswith("#"):
        return Lock(path.with_name(name[len(".~lock."):-1]), path, "office")
    if path.suffix.lower() in (".dwl", ".dwl2"):
        return Lock(path.with_suffix(".dwg"), path, "cad")
    return None


def _files(folder):
    for path in Path(folder).iterdir():
        if path.is_dir():
            if path.name not in SKIPPED:
                yield from _files(path)
        else:
            yield path


def locked_files(folders):
    """The documents held open under every existing folder, each once, in path order."""
    found = {}
    for folder in folders:
        if folder and Path(folder).is_dir():
            for path in _files(folder):
                lock = _lock(path)
                if lock:
                    found.setdefault(lock.marker, lock)
    return sorted(found.values(), key=lambda lock: str(lock.marker))


def describe(locks):
    """One line per document to close, for the message that stops a chain."""
    return "\n".join(f"- {lock.document} ({lock.program}; marker {lock.marker.name}: close the document, or delete the marker "
                      f"if no program has it open)" for lock in locks)
