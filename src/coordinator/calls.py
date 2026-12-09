"""The door into a harness: its own command line. The coordinator never opens or writes a file inside a harness."""
import json
import subprocess
import sys
from pathlib import Path

from coordinator.registry import CoordinatorError


def run(harness, arguments, runner=None):
    """Start ``python harness.py <arguments>`` in the harness's own process."""
    return (runner or subprocess.run)([sys.executable, harness.entry, *map(str, arguments)], cwd=harness.directory,
                                      capture_output=True, text=True)


def _said(done):
    return (done.stderr or done.stdout or "").strip()


def import_envelope(harness, directory, envelope, runner=None):
    """Ask the harness to list an envelope under the imports of its own project. True when it was added."""
    done = run(harness, ["import", directory, envelope], runner)
    if done.returncode != 0:
        raise CoordinatorError(f"{harness.id} could not record the import ({_said(done)}); update that harness: it needs the `import` command")
    return (done.stdout or "").strip().startswith("imported")


def apply_answers(harness, directory, answers_file, runner=None):
    """Ask the harness to save and apply the answers in a file. Returns ``(ok, message)``."""
    done = run(harness, ["questionnaire", directory, "apply", "--answers", answers_file], runner)
    return done.returncode == 0, _said(done)


def written_file(done):
    """The path a harness reports on a line ``written: <path>`` of its output, or None."""
    for line in reversed((done.stdout or "").splitlines()):
        if line.startswith("written:"):
            return Path(line.split(":", 1)[1].strip())
    return None


def show(harness, directory, what, runner=None):
    """What the harness says about its own project: ``project``, ``questions``, ``answers`` or ``requests`` (read-only JSON).

    Returns the parsed value (None when the harness has nothing of that kind), or raises when it cannot answer."""
    done = run(harness, ["show", directory, what], runner)
    if done.returncode != 0:
        raise CoordinatorError(f"{harness.id} cannot show {what} ({_said(done)})")
    try:
        return json.loads(done.stdout)
    except json.JSONDecodeError as error:
        raise CoordinatorError(f"{harness.id} answered {what} with something that is not JSON: {error}") from error


def has_project(harness, directory, runner=None):
    """True when the harness has a project in that folder (the folder must exist; nothing is started otherwise)."""
    if not Path(directory).is_dir():
        return False
    return run(harness, ["show", directory, "project"], runner).returncode == 0
