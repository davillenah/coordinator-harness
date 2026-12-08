"""The hidden folder of a harness belongs to one discipline folder of one language, never to the project.

A harness keeps its own hidden folder (``.pvharness``, ``.modeler3d``: project file, inputs, cache, build) inside each
discipline folder. Each language has its own inputs, so the folders are never shared and never linked. An earlier
version of the coordinator linked them to ``.project/<discipline folder>/``; ``separate`` undoes that.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from coordinator import projects
from coordinator.registry import CoordinatorError

SHARED = ".project"


def internal_name(harness):
    """Hidden folder the harness uses inside a project, read from its registered handoff path."""
    return Path(harness.handoff_dir).parts[0]


def _is_link(path):
    """A symlink, or a Windows junction (what ``mklink /J`` creates)."""
    path = Path(path)
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def _make_link(link, target):
    link, target = Path(link), Path(target).resolve()
    if sys.platform == "win32":
        done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        if done.returncode != 0:
            message = (done.stdout or done.stderr).decode("utf-8", errors="replace").strip()
            raise CoordinatorError(f"cannot link {link} to {target}: {message}")
    else:
        os.symlink(target, link, target_is_directory=True)


def _same(link, target):
    try:
        return Path(link).resolve() == Path(target).resolve()
    except OSError:
        return False


def _absorb(source, target):
    """Move what ``source`` holds into ``target``. Refuses when the same name holds different content."""
    target.mkdir(parents=True, exist_ok=True)
    clashes = [item.name for item in source.iterdir() if (target / item.name).exists()]
    for name in clashes:
        a, b = source / name, target / name
        if a.is_file() and b.is_file() and a.read_bytes() == b.read_bytes():
            continue
        if a.is_dir() and b.is_dir():
            _absorb(a, b)
            continue
        raise CoordinatorError(f"{a} and {b} both exist and differ; keep one and run again")
    for item in list(source.iterdir()):
        if not (target / item.name).exists():
            shutil.move(str(item), str(target / item.name))


def separate(registry, project, discipline=None):
    """Replace each link to ``.project/<discipline folder>`` by a real hidden folder holding a copy of what it linked to.

    Returns ``[(path, state)]`` with state ``separated`` or ``ok`` (it was already a real folder). The shared copy is
    removed once every language has its own."""
    project = Path(project)
    report, shared_copies = [], set()
    for code, folder in projects.language_folders(project):
        for harness in registry.all():
            if discipline and harness.discipline != discipline:
                continue
            link = folder / harness.subfolder / internal_name(harness)
            if not _is_link(link):
                report += [(link, "ok")] if link.is_dir() else []
                continue
            target = Path(link).resolve()
            os.unlink(link) if link.is_symlink() else os.rmdir(link)  # the link only, never what it points to
            shutil.copytree(target, link)
            shared_copies.add(target)
            report.append((link, "separated"))
    for target in shared_copies:
        shutil.rmtree(target, ignore_errors=True)
    shared = project / SHARED
    if shared.is_dir() and not any(shared.iterdir()):
        shared.rmdir()
    return report
