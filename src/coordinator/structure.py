"""Structure check: every domain harness should have the same skeleton. Read-only; nothing in a harness is touched."""
import json
import re
import subprocess
import sys
from pathlib import Path


def load(file):
    return json.loads(Path(file).read_text(encoding="utf-8"))


def _package(harness):
    folders = [p for p in (harness.directory / "src").glob("*") if p.is_dir() and not p.name.startswith("__")]
    return folders[0] if len(folders) == 1 else None


def _commands(harness, runner):
    """Top-level command names, read from the harness's own ``--help`` output."""
    done = runner([sys.executable, harness.entry, "--help"], cwd=harness.directory, capture_output=True, text=True)
    block = re.search(r"\{([^}]+)\}", done.stdout or "")
    return set(block.group(1).split(",")) if block else set()


def check_common(directory, spec):
    """What lacks in ``directory`` compared with the tier every harness shares, the coordinator included."""
    root, common = Path(directory), spec["common"]
    missing = [f"file {p}" for p in common["files"] if not (root / p).is_file()]
    return missing + [f"folder {p}" for p in common["directories"] if not (root / p).is_dir()]


def check(harness, spec, runner=subprocess.run):
    """Return the list of things ``harness`` lacks compared with the standard (empty when it conforms)."""
    root, domain = harness.directory, spec["domain"]
    missing = check_common(root, spec)
    missing += [f"file {p}" for p in domain["files"] if not (root / p).is_file()]
    missing += [f"folder {p}" for p in domain["directories"] if not (root / p).is_dir()]
    package = _package(harness)
    if package is None:
        missing.append("folder src/<package> (exactly one)")
    else:
        missing += [f"folder src/{package.name}/{p}" for p in domain["package_directories"] if not (package / p).is_dir()]
    if harness.exists:
        present = _commands(harness, runner)
        missing += [f"command {c}" for c in domain["commands"] if c not in present]
    return missing
