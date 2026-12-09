"""Links inside a discipline folder: reported, never changed.

An earlier version of the coordinator linked the hidden folder of a harness to ``.project/<discipline folder>/``. A
harness folder is the harness's own territory, so the coordinator no longer links, moves, copies or removes anything
there. ``separate`` only lists the links it finds, so the person who owns the project can decide what to do with them.
"""
from pathlib import Path

from coordinator import projects


def _is_link(path):
    """A symlink, or a Windows junction (what ``mklink /J`` creates)."""
    path = Path(path)
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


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
