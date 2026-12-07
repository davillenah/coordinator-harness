"""PostToolUse hook: after an edit of code, run the coordinator tests (they take about two seconds)."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def relevant(path, root=ROOT):
    try:
        relative = Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        return False
    return relative.startswith(("src/", "tests/")) and relative.endswith(".py")


def main():
    event = json.load(sys.stdin)
    if not relevant(event.get("tool_input", {}).get("file_path", "") or "."):
        return 0
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    result = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=ROOT,
                            capture_output=True, text=True, timeout=120, env=environment)
    if result.returncode:
        print(result.stderr[-4000:], file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
