"""Keep the disciplines of one project in step: run each declared link and update the target's imports."""
from dataclasses import dataclass
from pathlib import Path

from coordinator import projects, router, shared
from coordinator.registry import CoordinatorError


@dataclass(frozen=True)
class Result:
    source: str
    target: str
    profile: str
    state: str          # "changed", "unchanged", "skipped" or "failed"
    detail: str = ""
    language: str = ""


def deliver_link(registry, folder, link, runner=None):
    """Run one link inside a project. Returns (destination, outputs, changed, import_added)."""
    harnesses = {h.discipline: h for h in registry.all()}
    for key in ("from", "to"):
        if link[key] not in harnesses:
            raise CoordinatorError(f"no harness for discipline {link[key]!r}")
    source_dir = Path(folder) / harnesses[link["from"]].subfolder
    target_dir = Path(folder) / harnesses[link["to"]].subfolder
    if not projects.find_config(source_dir, shared.internal_name(harnesses[link["from"]])):
        raise CoordinatorError(f"{link['from']} has no project in {Path(folder).name}")
    extra = {"runner": runner} if runner else {}
    destination, names, changed = router.route(harnesses[link["from"]], harnesses[link["to"]], source_dir,
                                               link["profile"], Path(folder) / projects.EXCHANGE, **extra)
    config = projects.find_config(target_dir, shared.internal_name(harnesses[link["to"]]))
    added = bool(config) and projects.add_import(target_dir, destination, config)
    return destination, names, changed, added


def sync(registry, project, runner=None):
    """Run every link of the project in each of its languages; a failing link never stops the others."""
    results = []
    links = projects.links_of(project)
    for code, folder in projects.language_folders(project):
        for link in links:
            label = (link["from"], link["to"], link["profile"])
            try:
                _, names, changed, added = deliver_link(registry, folder, link, runner)
            except CoordinatorError as error:
                results.append(Result(*label, "failed", str(error), code))
                continue
            state = "changed" if changed or added else "unchanged"
            results.append(Result(*label, state, f"{len(names)} outputs" + (", import added" if added else ""), code))
    if not results:
        results.append(Result("-", "-", "-", "skipped", "the project declares no links"))
    return results
