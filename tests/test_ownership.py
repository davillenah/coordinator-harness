"""Ownership: the project belongs to the coordinator and a harness folder belongs to its harness.

Step 1 (the coordinator never writes inside a harness): an audit hook sees every write made while the coordinator
works, and none may land inside a discipline folder. The fake harness writes its own files with the guard off.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from coordinator import envelope, forms, projects, questions, router, shared, sync
from coordinator.registry import CoordinatorError, Registry
from tests.fakes import FakeHarnessRunner, Guard

OUTPUTS = [{"name": "array.tilt", "value": 28, "unit": "deg", "origin": "calculated", "status": "preliminary"}]
ENVELOPE = {"contract_version": "1.0", "discipline": "a-harness", "project": "p", "outputs": OUTPUTS,
            "revision": envelope.revision_of(OUTPUTS)}


class OwnershipBase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        spec = {}
        for name in ("a-harness", "b-harness"):
            (self.tmp / name / "contracts").mkdir(parents=True)
            (self.tmp / name / "harness.py").write_text("")
            (self.tmp / name / "contracts" / "envelope.py").write_text('CONTRACT_VERSION = "1.0"\n')
            (self.tmp / name / "handoffs").mkdir()
            spec[name] = {"discipline": name, "path": name, "entry": "harness.py", "contract_file": "contracts/envelope.py",
                          "profiles_dir": "handoffs"}
        (self.tmp / "a-harness" / "handoffs" / "b.json").write_text("{}")
        (self.tmp / "harnesses.json").write_text(json.dumps({"harnesses": spec}))
        self.registry = Registry.load(self.tmp / "harnesses.json", self.tmp)
        self.project = projects.create(self.tmp / "00-projects", "demo", "real", ["es", "en"])
        for code in ("es", "en"):
            for name in ("a-harness", "b-harness"):
                folder = self.project / code / name
                (folder / ".hidden" / "questionnaire").mkdir(parents=True)
                (folder / ".hidden" / "project.json").write_text(json.dumps({"id": "demo"}))
            questions_file = self.project / code / "a-harness" / ".hidden" / "questionnaire" / "questions.json"
            questions_file.write_text(json.dumps([{"id": "q1", "label": "Largo", "type": "number", "path": "x.y", "status": "open"}]))

        def handoff(command, rest):
            out = Path(rest[0]) / ".hidden" / "handoff"
            out.mkdir(parents=True, exist_ok=True)
            (out / "b.json").write_text(json.dumps(ENVELOPE))
            return SimpleNamespace(returncode=0, stdout=f"written: {out / 'b.json'}", stderr="")
        self.runner = FakeHarnessRunner(handoff=handoff)
        projects.add_link(self.project, "a-harness", "b-harness", "b")
        self.guarded = [self.project / c / n for c in ("es", "en") for n in ("a-harness", "b-harness")]


class CoordinatorNeverWritesInsideAHarnessTest(OwnershipBase):
    def run_and_check(self, action):
        Guard.watch(*self.guarded)
        try:
            result = action()
        finally:
            found = Guard.stop()
        self.assertEqual([], found, "the coordinator wrote inside a harness folder")
        return result

    def test_sync_asks_the_harness_to_record_the_import(self):
        results = self.run_and_check(lambda: sync.sync(self.registry, self.project, self.runner))
        self.assertEqual(["changed"], sorted({r.state for r in results}))
        imported = [c for c in self.runner.calls if c[2] == "import"]
        self.assertEqual(2, len(imported))

    def test_form_answers_are_given_to_the_harness_in_a_file(self):
        answers = self.tmp / "answers.json"
        answers.write_text(json.dumps({"a-harness": {"q1": 5}}))
        report = self.run_and_check(lambda: forms.apply_answers(self.registry, self.project, "es", answers, self.runner))
        self.assertTrue(all(ok for _, _, ok, _ in report))
        saved = json.loads((self.project / "es" / "a-harness" / ".hidden" / "questionnaire" / "answers.json").read_text())
        self.assertEqual({"q1": 5}, saved)

    def test_forms_questions_and_listings_only_read(self):
        self.run_and_check(lambda: forms.build(self.registry, self.project, runner=self.runner))
        self.run_and_check(lambda: projects.listing(self.tmp / "00-projects", self.registry, self.runner))
        self.run_and_check(lambda: questions.ask_project(self.project, self.registry, self.runner))

    def test_links_are_reported_and_left_alone(self):
        self.run_and_check(lambda: shared.separate(self.registry, self.project))

    def test_the_guard_does_see_a_write_inside_a_harness(self):
        Guard.watch(*self.guarded)
        (self.project / "es" / "a-harness" / "stray.txt").write_text("x")
        self.assertEqual("open", Guard.stop()[0][0])


class ADifferentHarnessVersionIsSaidNotBypassed(OwnershipBase):
    def test_a_harness_without_import_fails_the_link_with_a_message_and_nothing_is_written_for_it(self):
        runner = FakeHarnessRunner(handoff=self.runner.handoff, has_import=False)
        Guard.watch(*self.guarded)
        results = sync.sync(self.registry, self.project, runner)
        self.assertEqual([], Guard.stop())
        self.assertEqual({"failed"}, {r.state for r in results})
        self.assertIn("needs the `import` command", results[0].detail)

    def test_a_harness_without_answers_option_reports_it(self):
        runner = FakeHarnessRunner(has_answers=False)
        answers = self.tmp / "answers.json"
        answers.write_text(json.dumps({"a-harness": {"q1": 5}}))
        report = forms.apply_answers(self.registry, self.project, "es", answers, runner)
        self.assertFalse(any(ok for _, _, ok, _ in report))
        self.assertIn("--answers", report[0][3])


class CoordinatorKnowsNothingOfAHarnessLayoutTest(OwnershipBase):
    """Step 2: where a harness keeps its files is the harness's business; it says what it knows through its command line."""

    FORBIDDEN = (".pvharness", ".modeler3d", "questionnaire_dir", "handoff_dir", "exchange.json", "questions.json")

    def test_no_module_of_the_coordinator_names_a_harness_internal_file_or_folder(self):
        source = Path(__file__).resolve().parents[1] / "src" / "coordinator"
        found = [(p.name, token) for p in sorted(source.glob("*.py")) for token in self.FORBIDDEN if token in p.read_text(encoding="utf-8")]
        self.assertEqual([], found)

    def test_a_registry_that_still_lists_the_old_internal_keys_loads(self):
        spec = json.loads((self.tmp / "harnesses.json").read_text())
        for entry in spec["harnesses"].values():
            entry.update({"handoff_dir": ".x/build/handoff", "questionnaire_dir": ".x/questionnaire"})
        (self.tmp / "old.json").write_text(json.dumps(spec))
        self.assertEqual(["a-harness", "b-harness"], [h.id for h in Registry.load(self.tmp / "old.json", self.tmp).all()])

    def test_the_file_a_handoff_wrote_is_the_one_the_harness_reports(self):
        source = self.registry.get("a-harness")
        runner = FakeHarnessRunner(handoff=lambda command, rest: SimpleNamespace(returncode=0, stdout="written: elsewhere.json", stderr=""))
        with self.assertRaises(CoordinatorError):
            router.run_handoff(source, self.project / "es" / "a-harness", "b", runner)
        silent = FakeHarnessRunner(handoff=lambda command, rest: SimpleNamespace(returncode=0, stdout="done", stderr=""))
        with self.assertRaises(CoordinatorError):
            router.run_handoff(source, self.project / "es" / "a-harness", "b", silent)

    def test_a_folder_that_does_not_exist_starts_no_harness(self):
        runner = FakeHarnessRunner()
        self.assertEqual({}, projects.disciplines_of(self.tmp / "nowhere", self.registry, runner))
        self.assertEqual([], runner.calls)

    def test_a_harness_without_the_show_command_is_named_in_the_error(self):
        broken = lambda *a, **k: SimpleNamespace(returncode=2, stdout="", stderr="invalid choice: 'show'")
        with self.assertRaises(CoordinatorError) as caught:
            questions.ask_project(self.project, self.registry, broken)
        self.assertIn("cannot show requests", str(caught.exception))

    def test_a_harness_with_no_questionnaire_adds_no_section(self):
        for code in ("es", "en"):
            (self.project / code / "a-harness" / ".hidden" / "questionnaire" / "questions.json").unlink()
        with self.assertRaises(CoordinatorError):
            forms.build(self.registry, self.project, runner=self.runner)


if __name__ == "__main__":
    unittest.main()
