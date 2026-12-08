"""Projects live outside every harness, in one folder (``00-projects``). Each project holds one sub-folder per discipline."""
import json
from pathlib import Path

from coordinator.registry import CoordinatorError

PROJECT_FILE = "project.json"
KINDS = ("real", "fictitious")
EXCHANGE = "exchange"


def project_dir(root, project_id):
    folder = Path(root) / project_id
    if not folder.is_dir():
        raise CoordinatorError(f"unknown project {project_id!r} in {root}")
    return folder


def disciplines_of(folder, registry):
    """``{discipline: path}`` for each discipline sub-folder that holds a harness project file."""
    found = {}
    for harness in registry.all():
        candidate = Path(folder) / harness.subfolder
        if (candidate / PROJECT_FILE).is_file():
            found[harness.discipline] = candidate
    return found


def language_folders(folder):
    """``[(language, path)]``: one entry per declared language, or ``[("", folder)]`` for a single-language project."""
    meta = Path(folder) / PROJECT_FILE
    languages = json.loads(meta.read_text(encoding="utf-8")).get("languages", []) if meta.is_file() else []
    return [(code, Path(folder) / code) for code in languages] or [("", Path(folder))]


def listing(root, registry):
    """One row per project: ``(id, kind, [disciplines])``; with languages, disciplines read ``es/photovoltaic``."""
    rows = []
    for folder in sorted(p for p in Path(root).glob("*") if p.is_dir()):
        meta = folder / PROJECT_FILE
        kind = json.loads(meta.read_text(encoding="utf-8")).get("kind", "?") if meta.is_file() else "?"
        found = [f"{code}/{name}" if code else name
                 for code, path in language_folders(folder) for name in sorted(disciplines_of(path, registry))]
        rows.append((folder.name, kind, found))
    return rows


def create(root, project_id, kind, languages=()):
    if kind not in KINDS:
        raise CoordinatorError(f"kind must be one of {', '.join(KINDS)}")
    folder = Path(root) / project_id
    if folder.exists():
        raise CoordinatorError(f"project {project_id!r} already exists")
    meta = {"id": project_id, "kind": kind}
    if languages:
        meta["languages"] = list(languages)
    for code in languages or [""]:
        (folder / code / "00_inputs").mkdir(parents=True)
    (folder / PROJECT_FILE).write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    return folder


def owner(root, path):
    """The folder that holds the discipline projects ``path`` belongs to (``<id>`` or ``<id>/<language>``), or None."""
    root, path = Path(root).resolve(), Path(path).resolve()
    return path.parent if root in path.parent.parents else None


def mailbox_for(root, path, fallback):
    """Exchange folder of the project that contains ``path``; the transient mailbox otherwise."""
    folder = owner(root, path)
    return folder / EXCHANGE if folder else Path(fallback)


def _read(file):
    return json.loads(Path(file).read_text(encoding="utf-8"))


def _write(file, data):
    Path(file).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def links_of(folder):
    """Declared links of a project: ``[{"from": discipline, "to": discipline, "profile": name}]``."""
    meta = Path(folder) / PROJECT_FILE
    return list(_read(meta).get("links", [])) if meta.is_file() else []


def add_link(folder, source, target, profile):
    meta = Path(folder) / PROJECT_FILE
    data = _read(meta) if meta.is_file() else {"id": Path(folder).name}
    link = {"from": source, "to": target, "profile": profile}
    if link not in data.setdefault("links", []):
        data["links"].append(link)
        _write(meta, data)
    return link


def find_config(directory, internal):
    """The project file of a discipline: in its hidden folder, or in view for a project laid out the old way."""
    for candidate in (Path(directory) / internal / PROJECT_FILE, Path(directory) / PROJECT_FILE):
        if candidate.is_file():
            return candidate
    return None


def add_import(target_project, envelope_file, config=None):
    """List the envelope under ``imports`` of the target's project.json (project data, never harness code).

    Returns True when the file was added, False when it was already listed.
    """
    meta = Path(config) if config else Path(target_project) / PROJECT_FILE
    data = _read(meta)
    relative = Path(envelope_file).resolve().relative_to(Path(target_project).resolve().parent).as_posix()
    entry = f"../{relative}"
    if entry in data.setdefault("imports", []):
        return False
    data["imports"].append(entry)
    _write(meta, data)
    return True
