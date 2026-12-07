"""What belongs to the project and not to a language lives once, in the hidden folder ``.project`` of the project.

A harness keeps its own hidden folder (``.pvharness``, ``.modeler3d``: cache, build, manifests) inside each discipline
folder, so two language folders would hold two copies. The coordinator keeps one copy in ``.project/<discipline folder>/``
and makes each harness's hidden folder a link to it, so the harness works unchanged and nothing is duplicated.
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


def share(registry, project):
    """Make each discipline's hidden folder a link to ``<project>/.project/<discipline folder>``.

    Returns ``[(path, state)]`` with state ``linked`` (new), ``moved`` (existing content absorbed) or ``ok``."""
    project = Path(project)
    report = []
    for code, folder in projects.language_folders(project):
        for harness in registry.all():
            directory = folder / harness.subfolder
            if not (directory / projects.PROJECT_FILE).is_file():
                continue
            link, target = directory / internal_name(harness), project / SHARED / harness.subfolder
            if _is_link(link):
                if not _same(link, target):
                    raise CoordinatorError(f"{link} is a link to somewhere else than {target}")
                report.append((link, "ok"))
                continue
            state = "linked"
            target.mkdir(parents=True, exist_ok=True)
            if link.is_dir():
                _absorb(link, target)
                shutil.rmtree(link)
                state = "moved"
            elif link.exists():
                raise CoordinatorError(f"{link} is a file, not a folder")
            _make_link(link, target)
            report.append((link, state))
    return report
