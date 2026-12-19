"""Projects live outside every harness, in one folder (``00-projects``). Each project holds one sub-folder per discipline."""
import json
from pathlib import Path

from coordinator import calls
from coordinator.registry import CoordinatorError

PROJECT_FILE = "project.json"
RULES_FILE = "WORKING_RULES.md"
RULES = Path(__file__).with_name("working-rules.md")
KINDS = ("real", "fictitious")
EXCHANGE = "exchange"


def project_dir(root, project_id):
    folder = Path(root) / project_id
    if not folder.is_dir():
        raise CoordinatorError(f"unknown project {project_id!r} in {root}")
    return folder


def disciplines_of(folder, registry, runner=None):
    """``{discipline: path}`` for each discipline sub-folder whose harness says it has a project there."""
    found = {}
    for harness in registry.all():
        candidate = Path(folder) / harness.subfolder
        if calls.has_project(harness, candidate.resolve(), runner):
            found[harness.discipline] = candidate
    return found


def language_folders(folder):
    """``[(language, path)]``: one entry per declared language, or ``[("", folder)]`` for a single-language project."""
    meta = Path(folder) / PROJECT_FILE
    languages = json.loads(meta.read_text(encoding="utf-8")).get("languages", []) if meta.is_file() else []
    return [(code, Path(folder) / code) for code in languages] or [("", Path(folder))]


def listing(root, registry, runner=None):
    """One row per project: ``(id, kind, [disciplines])``; with languages, disciplines read ``es/photovoltaic``."""
    rows = []
    for folder in sorted(p for p in Path(root).glob("*") if p.is_dir() and not p.name.startswith(".")):  # not .git
        meta = folder / PROJECT_FILE
        kind = json.loads(meta.read_text(encoding="utf-8")).get("kind", "?") if meta.is_file() else "?"
        found = [f"{code}/{name}" if code else name
                 for code, path in language_folders(folder) for name in sorted(disciplines_of(path, registry, runner))]
        rows.append((folder.name, kind, found))
    return rows


def is_fictitious(folder):
    """True when the project declares ``kind: fictitious``: only then may invented data travel between disciplines."""
    meta = Path(folder) / PROJECT_FILE
    return meta.is_file() and json.loads(meta.read_text(encoding="utf-8")).get("kind") == "fictitious"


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
    write_rules(folder)
    return folder


def write_rules(folder):
    """Write (or refresh) the working rules of a project session in the project (CHG-053). Returns the file."""
    target = Path(folder) / RULES_FILE
    target.write_bytes(RULES.read_bytes())
    return target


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
