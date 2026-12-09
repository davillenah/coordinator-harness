"""Question routing: match the ``requests`` of an envelope with what the other harnesses can publish."""
import json
from dataclasses import dataclass
from pathlib import Path

from coordinator import calls, envelope as contract
from coordinator.registry import CoordinatorError


@dataclass(frozen=True)
class Answer:
    request: str
    reason: str
    status: str          # "answerable", "ambiguous", "unpublished" (discipline exists, name does not), "no-harness"
    harness: str = ""
    profile: str = ""
    candidates: tuple = ()


def read_requests(file):
    """Return (asking discipline, project, requests) from an envelope file, after validating it."""
    data = contract.check(json.loads(Path(file).read_text(encoding="utf-8")))
    return data.get("discipline", ""), data.get("project", ""), list(data.get("requests") or [])


def resolve(request, registry, asking_discipline=""):
    """Find who can answer one request. Only harnesses of ``from_discipline`` are asked, never the asker itself."""
    name, wanted = request["name"], request.get("from_discipline", "")
    reason = request.get("reason", "")
    pool = [h for h in registry.by_discipline(wanted) if h.exists and h.discipline != asking_discipline]
    if not pool:
        return Answer(name, reason, "no-harness")
    found = [(h.id, profile) for h in pool for profile, names in h.catalog().items() if name in names]
    if not found:
        return Answer(name, reason, "unpublished", pool[0].id)
    if len(found) > 1:
        return Answer(name, reason, "ambiguous", found[0][0], found[0][1], tuple(found))
    return Answer(name, reason, "answerable", found[0][0], found[0][1], tuple(found))


def resolve_all(file, registry):
    asking, project, requests = read_requests(file)
    if not requests:
        raise CoordinatorError("the envelope has no requests")
    return asking, project, [resolve(r, registry, asking) for r in requests]


def distinct_requests(data):
    """Every distinct request of an exchange (``modules`` list of envelopes) or of a single envelope, as ``(discipline, [requests])``."""
    envelopes = data["modules"] if isinstance(data.get("modules"), list) else [data]
    seen, found = set(), []
    for item in envelopes:
        for request in item.get("requests") or []:
            key = (request.get("name"), request.get("from_discipline"))
            if key not in seen:
                seen.add(key)
                found.append(request)
    return data.get("discipline", ""), found


def ask_project(project, registry, runner=None):
    """Resolve the open requests of every discipline of a project, in each language. Returns ``[(label, Answer)]``.

    Each harness reports its own open requests; the coordinator never opens a file inside a harness."""
    from coordinator import projects
    rows = []
    for code, folder in projects.language_folders(project):
        for harness in registry.all():
            directory = Path(folder) / harness.subfolder
            if not directory.is_dir():
                continue
            reported = calls.show(harness, directory.resolve(), "requests", runner)
            if reported:
                asking, requests = reported.get("discipline", ""), list(reported.get("requests") or [])
                label = f"{code}/{asking or harness.discipline}" if code else asking or harness.discipline
                rows += [(label, resolve(r, registry, asking or harness.discipline)) for r in requests]
    return rows
