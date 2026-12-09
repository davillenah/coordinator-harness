"""Routing: ask a harness for a handover through its own command line, check it, and leave it in the mailbox."""
import json
import shutil
import subprocess
from pathlib import Path

from coordinator import calls, envelope as contract
from coordinator.registry import CoordinatorError


def run_handoff(source, project, profile, runner=subprocess.run, allow_synthetic=False):
    """Run ``handoff`` in the source harness (its own process, its own rules) and return the file it wrote."""
    if profile not in source.profiles():
        raise CoordinatorError(f"{source.id} has no profile {profile!r}; available: {', '.join(source.profiles()) or 'none'}")
    arguments = ["handoff", Path(project).resolve(), "--profile", profile] + (["--allow-synthetic"] if allow_synthetic else [])
    done = calls.run(source, arguments, runner)
    if done.returncode != 0:
        raise CoordinatorError(f"{source.id} handoff failed: {(done.stderr or done.stdout).strip()}")
    produced = calls.written_file(done)
    if produced is None or not produced.is_file():
        raise CoordinatorError(f"{source.id} did not say which file it wrote (a line `written: <path>`)")
    return produced


def deliver(source, target, produced, mailbox):
    """Validate the envelope and copy it to ``mailbox/<source>-to-<target>/``. Nothing inside a harness is touched."""
    data = contract.check(json.loads(Path(produced).read_text(encoding="utf-8")))
    folder = Path(mailbox) / f"{source.id}-to-{target.id}"
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / f"{data.get('project', 'project')}.json"
    if destination.is_file() and json.loads(destination.read_text(encoding="utf-8")).get("revision") == data.get("revision"):
        return destination, [o["name"] for o in data["outputs"]], False
    shutil.copyfile(produced, destination)
    return destination, [o["name"] for o in data["outputs"]], True


def route(source, target, project, profile, mailbox, runner=subprocess.run, allow_synthetic=False):
    produced = run_handoff(source, project, profile, runner, allow_synthetic)
    return deliver(source, target, produced, mailbox)
