"""The job of a project: the folder the client receives, apart from the workshop where the disciplines work.

The workshop is the project in ``00-projects/<id>/`` (inputs, discipline folders, forms, exchange). The job is the
delivery folder of the client (editable tree and deliverables), wherever the user keeps it. Only the coordinator knows
both: it keeps the job of each language in the project's ``project.json`` (``jobs``) and gives it to each harness on
every call (``--job``). A harness never stores where the job lives, and the coordinator never writes in it: the folder
tree, the editable documents and the issued revisions are written by each harness, through its own command line.

A harness takes part only when its command line offers the command (and the ``--job`` option); the others are
reported as skipped, so harnesses gain the feature one at a time (ADR 0009).
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path

from coordinator import calls, delivery, locks, projects
from coordinator.registry import CoordinatorError

KEY = "jobs"
COMMANDS = re.compile(r"\{([^}]+)\}")


@dataclass(frozen=True)
class Step:
    language: str
    discipline: str
    state: str  # "done", "skipped" or "failed"
    detail: str = ""


def _read(folder):
    meta = Path(folder) / projects.PROJECT_FILE
    return json.loads(meta.read_text(encoding="utf-8")) if meta.is_file() else {"id": Path(folder).name}


def jobs_of(folder):
    """``{language: job folder}`` declared by the project ("" for a project without language folders)."""
    return {code: Path(path) for code, path in _read(folder).get(KEY, {}).items()}


def set_job(folder, job, language=None):
    """Record the job folder of one language of the project. Returns ``(language, path)``."""
    folder = Path(folder).resolve()
    codes = [code for code, _ in projects.language_folders(folder)]
    if language is None:
        if len(codes) != 1:
            raise CoordinatorError(f"the project has the languages {', '.join(codes)}: say which one with --language")
        language = codes[0]
    if language not in codes:
        raise CoordinatorError(f"the project has no language {language!r}; it has {', '.join(c or '(none)' for c in codes)}")
    job = Path(job).resolve()
    if job == folder or folder in job.parents:
        raise CoordinatorError(f"{job}: the job is the client's folder and cannot be inside the project, where the disciplines work")
    data = _read(folder)
    data.setdefault(KEY, {})[language] = str(job)
    (folder / projects.PROJECT_FILE).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return language, job


class Offer:
    """What a harness's command line offers, read from its own ``--help`` (asked once per command)."""

    def __init__(self, harness, runner=None):
        self.harness, self.runner, self._help = harness, runner, {}

    def _text(self, command=None):
        key = command or ""
        if key not in self._help:
            done = calls.run(self.harness, [command, "--help"] if command else ["--help"], self.runner)
            self._help[key] = (done.stdout or "") if done.returncode == 0 else ""
        return self._help[key]

    def has(self, command):
        found = COMMANDS.search(self._text())
        return bool(found) and command in found.group(1).split(",")

    def option(self, command, name):
        return name in self._text(command)


def _targets(registry, project, runner):
    """``(language, job, harness, discipline folder)`` for every discipline project of every language with a job."""
    declared = jobs_of(project)
    if not declared:
        raise CoordinatorError("the project declares no job folder: record it with `job <project> <folder>`")
    for code, folder in projects.language_folders(project):
        if code not in declared:
            continue
        found = projects.disciplines_of(folder, registry, runner)
        for harness in registry.all():
            if harness.discipline in found:
                yield code, declared[code], harness, found[harness.discipline].resolve()


def _call(harness, arguments, runner):
    """Run one command; the detail is the harness's own last line (its error, or where it wrote)."""
    done = calls.run(harness, arguments, runner)
    if done.returncode != 0:
        return "failed", (done.stderr or done.stdout or "no message").strip().splitlines()[-1]
    said = [line for line in (done.stdout or "").splitlines() if line.strip()]
    return "done", said[0].strip() if said else ""


def _check_locks(project, targets):
    """Stop before the first harness runs when a document of the project or of a job is held open (CHG-050)."""
    held = locks.locked_files([project, *sorted({job for _, job, _, _ in targets})])
    if held:
        raise CoordinatorError("documents held open by another program; close them and run again:\n" + locks.describe(held))


def _each(registry, project, command, build, runner, held_stops=True):
    steps, offers = [], {}
    targets = list(_targets(registry, project, runner))
    if held_stops:
        _check_locks(project, targets)
    for code, job, harness, directory in targets:
        offer = offers.setdefault(harness.id, Offer(harness, runner))
        if not offer.has(command) or (command != "layout" and not offer.option(command, "--job")):
            steps.append(Step(code, harness.discipline, "skipped", f"{harness.id} does not offer `{command}` for a job folder yet"))
            continue
        state, detail = _call(harness, build(code, job, directory, offer), runner)
        steps.append(Step(code, harness.discipline, state, detail))
    return steps


def _language(arguments, code, offer, command):
    return arguments + ["--lang", code] if code and offer.option(command, "--lang") else arguments


def layout(registry, project, runner=None):
    """Ask each discipline to create, in the job of each language, the folders it delivers into."""
    return _each(registry, project, "layout",
                 lambda code, job, directory, offer: _language(["layout", job], code, offer, "layout"), runner)


def publish(registry, project, offline=False, runner=None):
    """Ask each discipline to run its project and write its editable documents in the job."""
    def build(code, job, directory, offer):
        arguments = _language(["run", directory, "--job", job], code, offer, "run")
        return arguments + ["--offline"] if offline and offer.option("run", "--offline") else arguments
    return _each(registry, project, "run", build, runner)


def issue(registry, project, revision="0", code=None, preliminary=False, no_office=False, runner=None):
    """Ask each discipline to issue its part of a revision of the job (deliverables folder of the job)."""
    def build(language, job, directory, offer):
        arguments = ["issue", directory, "--job", job, "--rev", revision]
        arguments += ["--code", code] if code else []
        arguments += ["--preliminary"] if preliminary else []
        return arguments + (["--no-office"] if no_office else [])
    return _each(registry, project, "issue", build, runner)


def delivery_check(registry, project, runner=None):
    """The delivery check of every language (CHG-051): ``(steps of each harness's own check, findings of the coordinator)``.

    Nothing stops on a document held open here: it is one more finding."""
    words = delivery.forbidden_words(project)
    found = {}
    for job in sorted({job for _, job, _, _ in _targets(registry, project, runner)}):
        for f in delivery.findings(project, job, words):
            found.setdefault((f.check, f.path, f.detail), f)
    steps = _each(registry, project, "delivery-check",
                  lambda code, job, directory, offer: _language(["delivery-check", directory, "--job", job], code, offer, "delivery-check"),
                  runner, held_stops=False)
    return steps, list(found.values())
