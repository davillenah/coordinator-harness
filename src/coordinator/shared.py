"""Links inside a discipline folder: reported, never changed.

An earlier version of the coordinator linked the hidden folder of a harness to ``.project/<discipline folder>/``. A
harness folder is the harness's own territory, so the coordinator no longer links, moves, copies or removes anything
there. ``separate`` only lists the links it finds, so the person who owns the project can decide what to do with them.
"""
import os
import stat
from pathlib import Path

from coordinator import projects


def _is_link(path):
    """A symlink, or a Windows junction (what ``mklink /J`` creates)."""
    path = Path(path)
    if path.is_symlink():
        return True
    if hasattr(path, "is_junction"):  # Python 3.12 and later
        return path.is_junction()
    try:  # Python 3.11: a junction is a reparse point tagged as a mount point
        tag = os.lstat(path).st_reparse_tag
    except (OSError, AttributeError):
        return False
    return tag == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def separate(registry, project, discipline=None):
    """Links found directly inside each discipline folder of each language: ``[(path, "link")]``. Nothing is changed."""
    found = []
    for code, folder in projects.language_folders(Path(project)):
        for harness in registry.all():
            if discipline and harness.discipline != discipline:
                continue
            directory = folder / harness.subfolder
            if directory.is_dir():
                found += [(item, "link") for item in sorted(directory.iterdir()) if _is_link(item)]
    return found
