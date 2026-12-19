"""Test doubles: a harness that answers on its command line, and the guard that proves who writes where.

``FakeHarnessRunner`` stands in for the subprocess the coordinator starts. Everything it writes is written *by the
harness*, so it runs with the guard switched off; everything else that happens while the guard is on is the coordinator.
"""
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

PROJECT_FILE = "project.json"


class Guard:
    """Records every write the coordinator makes below a guarded folder (an audit hook sees them all)."""

    WRITE_EVENTS = {"os.mkdir", "os.remove", "os.rename", "os.rmdir", "shutil.copyfile", "shutil.copytree", "shutil.move",
                    "shutil.rmtree", "os.symlink", "os.link"}
    roots = []
    violations = []
    inside_harness = 0
    installed = False

    @classmethod
    def install(cls):
        if not cls.installed:
            sys.addaudithook(cls._hook)
            cls.installed = True

    @classmethod
    def _hook(cls, event, args):
        if not cls.roots or cls.inside_harness:
            return
        if event == "open":
            path, mode, flags = args
            writes = (isinstance(mode, str) and any(c in mode for c in "wax+")) or \
                     (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
            targets = [path] if writes else []
        elif event in ("shutil.copyfile", "shutil.copytree"):
            targets = [args[1]]  # the source is only read
        elif event in cls.WRITE_EVENTS:
            targets = [a for a in args if isinstance(a, (str, bytes, os.PathLike))]
        else:
            return
        for target in targets:
            try:
                resolved = Path(os.fsdecode(target)).resolve()
            except (OSError, ValueError):
                continue
            if any(root == resolved or root in resolved.parents for root in cls.roots):
                cls.violations.append((event, str(resolved)))

    @classmethod
    def watch(cls, *roots):
        cls.install()
        cls.roots = [Path(r).resolve() for r in roots]
        cls.violations = []

    @classmethod
    def stop(cls):
        found = list(cls.violations)
        cls.roots, cls.violations = [], []
        return found


class FakeHarnessRunner:
    """The command line of a harness, as far as the coordinator uses it. ``handoff`` is supplied by each test."""

    COMMANDS = ("handoff", "import", "questionnaire", "show", "layout", "run", "issue", "delivery-check")

    def __init__(self, handoff=None, has_import=True, has_answers=True, written="written: {file}", job=True):
        self.handoff, self.has_import, self.has_answers, self.written = handoff, has_import, has_answers, written
        self.job = job  # False: a harness of an earlier version, without layout, --job or issue
        self.calls = []

    def __call__(self, command, cwd=None, capture_output=None, text=None, **kwargs):
        self.calls.append(list(command))
        Guard.inside_harness += 1
        try:
            return self._run(command)
        finally:
            Guard.inside_harness -= 1

    def _ok(self, out=""):
        return SimpleNamespace(returncode=0, stdout=out, stderr="")

    def _fail(self, message):
        return SimpleNamespace(returncode=2, stdout="", stderr=message)

    def _run(self, command):
        name, rest = command[2], command[3:]
        if name == "--help":
            offered = [c for c in self.COMMANDS if self.job or c not in ("layout", "issue", "delivery-check")]
            return self._ok(f"usage: harness {{{','.join(offered)}}} ...")
        if rest == ["--help"]:
            return self._ok("usage: [--lang LANG] [--offline]" + (" [--job JOB]" if self.job else ""))
        if name in ("layout", "run", "issue") and self.job:
            return self._job(name, rest)
        if name == "delivery-check" and self.job:
            bad = Path(rest[rest.index("--job") + 1]) / "overlap.txt"
            return self._fail(f"{bad}: two texts overlap") if bad.is_file() else self._ok("delivery check: nothing to fix")
        if name == "handoff":
            return self.handoff(command, rest) if self.handoff else self._fail("no handoff")
        if name == "import":
            if not self.has_import:
                return self._fail("invalid choice: 'import'")
            project, envelope = Path(rest[0]), Path(rest[1])
            file = next(c for c in (project / ".hidden" / PROJECT_FILE, project / PROJECT_FILE) if c.is_file())
            data = json.loads(file.read_text(encoding="utf-8"))
            entry = Path(os.path.relpath(envelope.resolve(), project.resolve())).as_posix()
            if entry in data.setdefault("imports", []):
                return self._ok("already imported")
            data["imports"].append(entry)
            file.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            return self._ok("imported")
        if name == "questionnaire" and rest[1] == "apply":
            if "--answers" in rest and not self.has_answers:
                return self._fail("unrecognized arguments: --answers")
            folder = next(c for c in (Path(rest[0]) / ".hidden" / "questionnaire", Path(rest[0]) / "questionnaire") if c.is_dir())
            if "--answers" in rest:
                (folder / "answers.json").write_text(Path(rest[rest.index("--answers") + 1]).read_text(encoding="utf-8"), encoding="utf-8")
            return self._ok("applied")
        if name == "show":
            return self._show(Path(rest[0]), rest[1])
        return self._fail(f"unknown command {name}")

    def _job(self, name, rest):
        """What a delivery harness does in the job folder: its own folders, its editable document, its revision."""
        job = Path(rest[0] if name == "layout" else rest[rest.index("--job") + 1])
        if not job.is_dir() and name != "layout":
            return self._fail(f"error: {job}: the job folder does not exist")
        if name == "layout":
            (job / "02_Editables").mkdir(parents=True, exist_ok=True)
            return self._ok(f"created folders in {job}")
        if name == "run":
            (job / "02_Editables" / f"{Path(rest[0]).name}.md").write_text("memo", encoding="utf-8")
            return self._ok(f"published: {job / '02_Editables'}")
        folder = job / "03_Entregables" / f"Rev_{rest[rest.index('--rev') + 1]}"
        folder.mkdir(parents=True, exist_ok=True)
        return self._ok(f"issue: {folder}")

    def _first(self, directory, *relative):
        """The first of these files that exists in the discipline folder (hidden or in view), as the real harness resolves it."""
        for candidate in [directory / ".hidden" / Path(*relative), directory / Path(*relative)]:
            if candidate.is_file():
                return candidate
        return None

    def _show(self, directory, what):
        if what == "project":
            found = self._first(directory, PROJECT_FILE) or next(iter(sorted(directory.glob("*/" + PROJECT_FILE))), None)
            return self._ok(json.dumps({"id": "x"})) if found else SimpleNamespace(returncode=1, stdout="", stderr="no project")
        if what == "questions":
            found = self._first(directory, "questionnaire", "questions.json")
            return self._ok(found.read_text(encoding="utf-8") if found else "null")
        if what == "answers":
            found = self._first(directory, "questionnaire", "answers.json")
            return self._ok(found.read_text(encoding="utf-8") if found else "{}")
        if what == "requests":
            found = self._first(directory, "build", "exchange.json") or self._first(directory, "exchange.json")
            if not found:
                return self._ok("null")
            from coordinator import questions
            asking, requests = questions.distinct_requests(json.loads(found.read_text(encoding="utf-8")))
            return self._ok(json.dumps({"discipline": asking, "requests": requests}))
        return self._fail(f"unknown subject {what}")
