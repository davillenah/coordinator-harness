"""CHG-050: a chain does not start while a document of the project or of its job is held open by another program."""
import unittest
from pathlib import Path
import tempfile

from coordinator import jobs, locks
from coordinator.registry import CoordinatorError
from tests.test_jobs import JobTest


class MarkerTest(unittest.TestCase):
    def test_every_program_leaves_its_own_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a" / ".git").mkdir(parents=True)
            for name in ("~$memoria.docx", "a/.~lock.lista.xlsx#", "a/plano.dwl", "a/plano.dwl2", "a/plano.dwg", "a/.git/~$x.docx"):
                (root / name).write_text("", encoding="utf-8")
            found = locks.locked_files([root, root / "missing"])
        self.assertEqual(sorted((lock.document.name, lock.program) for lock in found),
                         [("lista.xlsx", "office"), ("memoria.docx", "office"), ("plano.dwg", "cad"), ("plano.dwg", "cad")])
        self.assertIn("close the document", locks.describe(found))


class ChainTest(JobTest):
    def test_publish_stops_before_any_harness_runs(self):
        jobs.layout(self.registry, self.project, self.runner)
        (self.job / "~$memoria.docx").write_text("", encoding="utf-8")
        calls = []
        runner = lambda *a, **k: calls.append(a) or self.runner(*a, **k)  # noqa: E731
        with self.assertRaisesRegex(CoordinatorError, "memoria.docx"):
            jobs.publish(self.registry, self.project, True, runner)
        self.assertFalse([c for c in calls if "run" in str(c)])
        (self.job / "~$memoria.docx").unlink()
        self.assertTrue(jobs.publish(self.registry, self.project, True, self.runner))


if __name__ == "__main__":
    unittest.main()
