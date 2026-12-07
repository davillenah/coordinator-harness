"""Question routing: match the ``requests`` of an envelope with what the other harnesses can publish."""
import json
from dataclasses import dataclass
from pathlib import Path

from coordinator import envelope as contract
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


def requests_of_exchange(file):
    """Every distinct request found in an exchange file (``modules`` list of envelopes) or in a single envelope."""
    data = json.loads(Path(file).read_text(encoding="utf-8"))
    envelopes = data["modules"] if isinstance(data.get("modules"), list) else [data]
    seen, found = set(), []
    for item in envelopes:
        for request in item.get("requests") or []:
            key = (request.get("name"), request.get("from_discipline"))
            if key not in seen:
                seen.add(key)
                found.append(request)
    return data.get("discipline", ""), found


def ask_project(project, registry):
    """Resolve the open requests of every discipline of a project, in each language. Returns ``[(label, Answer)]``."""
    from coordinator import projects
    rows = []
    for code, folder in projects.language_folders(project):
        for harness in registry.all():
            exchange = Path(folder) / harness.subfolder / Path(harness.handoff_dir).parent / "exchange.json"
            if exchange.is_file():
                asking, requests = requests_of_exchange(exchange)
                label = f"{code}/{asking or harness.discipline}" if code else asking or harness.discipline
                rows += [(label, resolve(r, registry, asking or harness.discipline)) for r in requests]
    return rows
