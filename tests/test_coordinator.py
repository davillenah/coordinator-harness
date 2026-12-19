import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from coordinator import discovery, envelope, forms, projects, shared, questions, router, structure, sync
from coordinator.registry import CoordinatorError, Registry
from tests.fakes import FakeHarnessRunner


def make_envelope(**changes):
    outputs = [{"name": "array.tilt", "value": 28, "unit": "deg", "origin": "calculated", "status": "preliminary"}]
    data = {"contract_version": "1.0", "discipline": "photovoltaic", "project": "p", "outputs": outputs,
            "revision": envelope.revision_of(outputs)}
    return {**data, **changes}


class EnvelopeTest(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(envelope.check(make_envelope()))

    def test_tampered_revision_is_rejected(self):
        data = make_envelope()
        data["outputs"][0]["value"] = 99
        with self.assertRaises(CoordinatorError):
            envelope.check(data)

    def test_other_major_is_rejected(self):
        with self.assertRaises(CoordinatorError):
            envelope.check(make_envelope(contract_version="2.0"))

    def test_minor_1_1_is_accepted(self):
        self.assertTrue(envelope.check(make_envelope(contract_version="1.1")))


class RegistryAndRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for name in ("a-harness", "b-harness"):
            (self.tmp / name / "contracts").mkdir(parents=True)
            (self.tmp / name / "harness.py").write_text("")
            (self.tmp / name / "contracts" / "envelope.py").write_text('CONTRACT_VERSION = "1.0"\n')
            (self.tmp / name / "handoffs").mkdir()
        (self.tmp / "a-harness" / "handoffs" / "b.json").write_text("{}")
        spec = {n: {"discipline": n, "path": n, "entry": "harness.py", "contract_file": "contracts/envelope.py",
                    "profiles_dir": "handoffs"} for n in ("a-harness", "b-harness")}
        registry_file = self.tmp / "harnesses.json"
        registry_file.write_text(json.dumps({"harnesses": spec}))
        self.registry = Registry.load(registry_file, self.tmp)

    def test_versions_and_profiles_are_read_as_text(self):
        harness = self.registry.get("a-harness")
        self.assertEqual("1.0", harness.contract_version())
        self.assertEqual(["b"], harness.profiles())

    def test_unknown_harness(self):
        with self.assertRaises(CoordinatorError):
            self.registry.get("zzz")

    def test_route_runs_the_source_and_fills_the_mailbox(self):
        project = self.tmp / "project"

        def runner(command, cwd, capture_output, text):
            (project / "out").mkdir(parents=True)
            (project / "out" / "b.json").write_text(json.dumps(make_envelope()))
            return SimpleNamespace(returncode=0, stdout=f"written: {project / 'out' / 'b.json'}", stderr="")

        source, target = self.registry.get("a-harness"), self.registry.get("b-harness")
        destination, names, changed = router.route(source, target, project, "b", self.tmp / "mailbox", runner)
        self.assertEqual(["array.tilt"], names)
        self.assertTrue(destination.is_file())
        self.assertEqual("a-harness-to-b-harness", destination.parent.name)

    def test_fictitious_projects_may_carry_invented_data(self):
        seen = []
        project = self.tmp / "project"

        def runner(command, cwd, capture_output, text):
            seen.append(command)
            (project / "out").mkdir(parents=True, exist_ok=True)
            (project / "out" / "b.json").write_text(json.dumps(make_envelope()))
            return SimpleNamespace(returncode=0, stdout=f"written: {project / 'out' / 'b.json'}", stderr="")

        source, target = self.registry.get("a-harness"), self.registry.get("b-harness")
        router.route(source, target, project, "b", self.tmp / "m1", runner)
        router.route(source, target, project, "b", self.tmp / "m2", runner, allow_synthetic=True)
        self.assertNotIn("--allow-synthetic", seen[0])
        self.assertIn("--allow-synthetic", seen[1])

    def test_failed_source_is_reported(self):
        source, target = self.registry.get("a-harness"), self.registry.get("b-harness")
        runner = lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr="boom")
        with self.assertRaises(CoordinatorError):
            router.route(source, target, self.tmp, "b", self.tmp / "mailbox", runner)


class QuestionsTest(RegistryAndRouteTest):
    def setUp(self):
        super().setUp()
        (self.tmp / "b-harness" / "handoffs" / "a.json").write_text(json.dumps({"outputs": ["fire.access_width"]}))
        self.registry = Registry.load(self.tmp / "harnesses.json", self.tmp)

    def ask(self, name, discipline):
        return questions.resolve({"name": name, "from_discipline": discipline, "reason": "x"}, self.registry, "a-harness")

    def test_answerable(self):
        answer = self.ask("fire.access_width", "b-harness")
        self.assertEqual(("answerable", "b-harness", "a"), (answer.status, answer.harness, answer.profile))

    def test_unpublished_name(self):
        self.assertEqual("unpublished", self.ask("fire.other", "b-harness").status)

    def test_unknown_discipline(self):
        self.assertEqual("no-harness", self.ask("fire.access_width", "zzz").status)

    def test_asker_is_never_asked(self):
        self.assertEqual("no-harness", self.ask("fire.access_width", "a-harness").status)

    def test_envelope_without_requests_is_refused(self):
        file = self.tmp / "e.json"
        file.write_text(json.dumps(make_envelope()))
        with self.assertRaises(CoordinatorError):
            questions.resolve_all(file, self.registry)


class StructureTest(RegistryAndRouteTest):
    SPEC = {"common": {"files": ["CLAUDE.md"], "directories": ["tests"]},
            "domain": {"files": ["harness.py"], "directories": ["handoffs"], "package_directories": [],
                       "commands": ["run", "handoff"]}}

    def test_reports_every_difference(self):
        (self.tmp / "a-harness" / "src" / "pkg").mkdir(parents=True)
        runner = lambda *a, **k: SimpleNamespace(stdout="usage: x {run,new}", returncode=0)
        missing = structure.check(self.registry.get("a-harness"), self.SPEC, runner)
        self.assertEqual(["file CLAUDE.md", "folder tests", "command handoff"], missing)

    def test_common_tier_alone_is_checked_for_the_coordinator(self):
        self.assertEqual(["file CLAUDE.md", "folder tests"], structure.check_common(self.tmp / "a-harness", self.SPEC))

    def test_package_must_be_unique(self):
        runner = lambda *a, **k: SimpleNamespace(stdout="{run,handoff}", returncode=0)
        self.assertIn("folder src/<package> (exactly one)", structure.check(self.registry.get("a-harness"), self.SPEC, runner))


class ProjectsTest(RegistryAndRouteTest):
    def test_create_list_and_disciplines(self):
        root = self.tmp / "00-projects"
        projects.create(root, "demo", "fictitious")
        (root / "demo" / "a-harness").mkdir()
        (root / "demo" / "a-harness" / "project.json").write_text("{}")
        self.assertEqual([("demo", "fictitious", ["a-harness"])], projects.listing(root, self.registry, FakeHarnessRunner()))
        rules = (root / "demo" / projects.RULES_FILE).read_text(encoding="utf-8")
        self.assertIn("Back up scripts with git", rules)  # CHG-053: every project carries the working rules
        (root / "demo" / projects.RULES_FILE).write_text("old", encoding="utf-8")
        self.assertEqual(projects.write_rules(root / "demo").read_text(encoding="utf-8"), rules)
        with self.assertRaises(CoordinatorError):
            projects.create(root, "demo", "real")
        with self.assertRaises(CoordinatorError):
            projects.create(root, "other", "imaginary")

    def test_exchange_goes_inside_the_project_that_owns_the_path(self):
        root = self.tmp / "00-projects"
        inside = root / "demo" / "a-harness"
        inside.mkdir(parents=True)
        self.assertEqual(root.resolve() / "demo" / "exchange", projects.mailbox_for(root, inside, self.tmp / "mb"))
        self.assertEqual(self.tmp / "mb", projects.mailbox_for(root, self.tmp / "elsewhere", self.tmp / "mb"))


class SyncTest(RegistryAndRouteTest):
    def setUp(self):
        super().setUp()
        self.root = self.tmp / "00-projects"
        self.folder = projects.create(self.root, "demo", "fictitious")
        for name in ("a-harness", "b-harness"):
            (self.folder / name).mkdir()
            (self.folder / name / "project.json").write_text(json.dumps({"id": "demo"}))
        self.envelope = make_envelope()

        def handoff(command, rest):
            out = self.folder / "a-harness" / "out"
            out.mkdir(exist_ok=True)
            (out / "b.json").write_text(json.dumps(self.envelope))
            return SimpleNamespace(returncode=0, stdout=f"written: {out / 'b.json'}", stderr="")
        self.runner = FakeHarnessRunner(handoff=handoff)

    def test_sync_delivers_links_imports_then_reports_unchanged(self):
        projects.add_link(self.folder, "a-harness", "b-harness", "b")
        first = sync.sync(self.registry, self.folder, self.runner)[0]
        self.assertEqual(("changed", "1 outputs, import added"), (first.state, first.detail))
        imports = json.loads((self.folder / "b-harness" / "project.json").read_text())["imports"]
        self.assertEqual(["../exchange/a-harness-to-b-harness/p.json"], imports)
        self.assertEqual("unchanged", sync.sync(self.registry, self.folder, self.runner)[0].state)

    def test_changed_source_is_delivered_again(self):
        projects.add_link(self.folder, "a-harness", "b-harness", "b")
        sync.sync(self.registry, self.folder, self.runner)
        outputs = [{"name": "array.tilt", "value": 30, "unit": "deg", "origin": "calculated", "status": "preliminary"}]
        self.envelope = make_envelope(outputs=outputs, revision=envelope.revision_of(outputs))
        self.assertEqual("changed", sync.sync(self.registry, self.folder, self.runner)[0].state)

    def test_failing_link_does_not_stop_the_rest(self):
        projects.add_link(self.folder, "zzz", "b-harness", "b")
        projects.add_link(self.folder, "a-harness", "b-harness", "b")
        states = [r.state for r in sync.sync(self.registry, self.folder, self.runner)]
        self.assertEqual(["failed", "changed"], states)

    def test_no_links(self):
        self.assertEqual("skipped", sync.sync(self.registry, self.folder, self.runner)[0].state)


class AskProjectTest(QuestionsTest):
    def test_requests_of_an_exchange_file_are_merged_without_duplicates(self):
        request = {"name": "fire.access_width", "from_discipline": "b-harness", "reason": "x"}
        file = self.tmp / "exchange.json"
        file.write_text(json.dumps({"discipline": "a-harness", "modules": [{"requests": [request]}, {"requests": [request]}, {}]}))
        discipline, found = questions.distinct_requests(json.loads(file.read_text()))
        self.assertEqual(("a-harness", [request]), (discipline, found))

    def test_project_questions_are_resolved(self):
        folder = self.tmp / "00-projects" / "demo"
        build = folder / "a-harness" / "out"
        build.parent.mkdir(parents=True)
        build.mkdir()
        (build.parent / "exchange.json").write_text(json.dumps({"discipline": "a-harness", "modules": [
            {"requests": [{"name": "fire.access_width", "from_discipline": "b-harness", "reason": "x"}]}]}))
        rows = questions.ask_project(folder, self.registry, FakeHarnessRunner())
        self.assertEqual([("a-harness", "answerable")], [(who, a.status) for who, a in rows])


class LanguagesAndFormsTest(RegistryAndRouteTest):
    NUMBER = {"id": "q1", "label": "Largo", "type": "number", "path": "x.y", "status": "open"}
    TEXT = {"id": "q2", "label": "Nota", "type": "text", "path": "x.z", "status": "open"}

    def setUp(self):
        super().setUp()
        spec = json.loads((self.tmp / "harnesses.json").read_text())
        spec["harnesses"]["a-harness"]["folder"] = "a_folder"
        (self.tmp / "harnesses.json").write_text(json.dumps(spec))
        self.registry = Registry.load(self.tmp / "harnesses.json", self.tmp)
        self.root = self.tmp / "00-projects"
        self.project = projects.create(self.root, "demo", "real", ["es", "en"])
        for code, label in (("es", "Largo"), ("en", "Length")):
            folder = self.project / code / "a_folder"
            (folder / "questionnaire").mkdir(parents=True)
            (folder / "project.json").write_text("{}")
            questions = [dict(self.NUMBER, label=label), dict(self.TEXT, label=label)]
            (folder / "questionnaire" / "questions.json").write_text(json.dumps(questions))
        self.runner = FakeHarnessRunner()

    def page(self, *parts):
        return self.project.joinpath(*parts).read_text(encoding="utf-8")

    def test_a_discipline_with_a_hidden_project_file_is_listed(self):
        folder = self.project / "es" / "a_folder"
        (folder / "out").mkdir()
        (folder / "project.json").rename(folder / "out" / "project.json")
        self.assertIn("es/a-harness", projects.listing(self.root, self.registry, self.runner)[0][2])

    def test_listing_shows_each_language(self):
        self.assertEqual([("demo", "real", ["es/a-harness", "en/a-harness"])], projects.listing(self.root, self.registry, self.runner))

    def test_exchange_is_per_language_folder(self):
        path = self.project / "en" / "a_folder"
        self.assertEqual((self.project / "en").resolve() / "exchange", projects.mailbox_for(self.root, path, self.tmp))

    def test_there_is_one_form_per_language_at_its_root(self):
        written = forms.build(self.registry, self.project, [("en/b-harness", "fire.x", "unpublished"), ("es/b-harness", "fire.y", "unpublished")], self.runner)
        names = sorted(str(p.relative_to(self.project)).replace("\\", "/") for p in written)
        self.assertEqual(["en/multidisciplinary-form.html", "es/formulario-multidisciplinario.html"], names)
        es, en = self.page("es", "formulario-multidisciplinario.html"), self.page("en", "multidisciplinary-form.html")
        self.assertIn("Formulario multidisciplinario", es)
        self.assertNotIn("Multidisciplinary form", es)
        self.assertIn("Multidisciplinary form", en)
        self.assertNotIn("Formulario multidisciplinario", en)
        self.assertIn("fire.y", es)
        self.assertNotIn("fire.x", es)
        self.assertIn("no publicado", es)
        self.assertIn("not published", en)

    def test_an_answer_in_one_language_marks_the_question_in_the_other(self):
        file = self.tmp / "answers.json"
        file.write_text(json.dumps({"a_folder": {"q1": 5, "q2": "free text"}}))
        report = forms.apply_answers(self.registry, self.project, "en", file, self.runner)
        self.assertEqual([("es", "a_folder"), ("en", "a_folder")], sorted([(c, n) for c, n, ok, m in report], reverse=True))
        forms.build(self.registry, self.project, runner=self.runner)
        done = json.loads(self.page("es", "formulario-multidisciplinario.html").split("const D = ")[1].split(";" + chr(10) + "const lang")[0])
        marks = done["sections"][0]["done"]
        self.assertEqual({"value": 5}, marks["q1"])
        self.assertEqual({"value": None}, marks["q2"])
        self.assertIn("YA FUE CONTESTADO", self.page("es", "formulario-multidisciplinario.html"))
        self.assertIn("ALREADY ANSWERED", self.page("en", "multidisciplinary-form.html"))

    def test_every_question_may_be_answered_not_applicable(self):
        forms.build(self.registry, self.project, runner=self.runner)
        es, en = self.page("es", "formulario-multidisciplinario.html"), self.page("en", "multidisciplinary-form.html")
        self.assertIn("No aplica (N/A)", es)
        self.assertIn("Not applicable (N/A)", en)
        self.assertIn('const NA = "N/A"', es)

    def test_texts_stay_in_their_language_and_numbers_are_mirrored(self):
        file = self.tmp / "answers.json"
        file.write_text(json.dumps({"a_folder": {"q1": 5, "q2": "free text"}}))
        forms.apply_answers(self.registry, self.project, "en", file, self.runner)
        own = json.loads((self.project / "en" / "a_folder" / "questionnaire" / "answers.json").read_text())
        other = json.loads((self.project / "es" / "a_folder" / "questionnaire" / "answers.json").read_text())
        self.assertEqual({"q1": 5, "q2": "free text"}, own)
        self.assertEqual({"q1": 5}, other)

    def form_data(self, language, name):
        return json.loads(self.page(language, name).split("const D = ")[1].split(";" + chr(10) + "const lang")[0])

    def test_the_form_asks_first_the_facts_that_block_the_discovery(self):
        (self.project / "discovery").mkdir()
        scenario = json.loads((discovery.FOLDER / "scenarios" / "sc_01.json").read_text(encoding="utf-8"))
        (self.project / "discovery" / "facts.json").write_text(json.dumps({"facts": scenario["facts"]}))
        forms.build(self.registry, self.project, runner=self.runner)
        for language, name, title in (("es", "formulario-multidisciplinario.html", "Descubrimiento"), ("en", "multidisciplinary-form.html", "Discovery")):
            with self.subTest(language=language):
                first = self.form_data(language, name)["sections"][0]
                self.assertEqual(first["folder"], "discovery")
                self.assertIn(title, first["discipline"])
                self.assertIn("earthing.scheme", [q["id"] for q in first["questions"]])

    def test_answers_to_the_discovery_become_given_facts(self):
        (self.project / "discovery").mkdir()
        (self.project / "discovery" / "facts.json").write_text(json.dumps({"facts": [{"key": "project.phase", "status": "unknown"}]}))
        file = self.tmp / "answers.json"
        file.write_text(json.dumps({"discovery": {"project.phase": "basic"}}))
        report = forms.apply_answers(self.registry, self.project, "es", file, self.runner)
        self.assertIn(("es", "discovery", True, "project.phase"), report)
        rows = json.loads((self.project / "discovery" / "facts.json").read_text(encoding="utf-8"))["facts"]
        self.assertEqual(rows, [{"key": "project.phase", "status": "given", "value": "basic"}])

    def test_without_discovery_facts_the_form_has_no_discovery_section(self):
        forms.build(self.registry, self.project, runner=self.runner)
        self.assertNotIn("discovery", [s["folder"] for s in self.form_data("es", "formulario-multidisciplinario.html")["sections"]])

    def test_unknown_language_or_nobody_is_refused(self):
        file = self.tmp / "answers.json"
        file.write_text(json.dumps({"zzz": {"q": 1}}))
        with self.assertRaises(CoordinatorError):
            forms.apply_answers(self.registry, self.project, "en", file)
        with self.assertRaises(CoordinatorError):
            forms.apply_answers(self.registry, self.project, "fr", file)

    def test_sync_runs_links_in_every_language(self):
        projects.add_link(self.project, "a-harness", "b-harness", "b")
        (self.project / "es" / "b-harness").mkdir()
        results = sync.sync(self.registry, self.project, lambda *a, **k: SimpleNamespace(returncode=1, stdout="", stderr="x"))
        self.assertEqual(["es", "en"], [r.language for r in results])


def make_link(link, target):
    """A symlink, or a Windows junction, as an earlier version of the coordinator left them."""
    link, target = Path(link), Path(target).resolve()
    if sys.platform == "win32":
        done = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
        if done.returncode != 0:
            raise unittest.SkipTest("cannot create a junction here")
    else:
        os.symlink(target, link, target_is_directory=True)


class LinksAreReportedNotChangedTest(RegistryAndRouteTest):
    """An earlier version linked the hidden folder of every language to ``.project``; the coordinator only reports them now."""

    def setUp(self):
        super().setUp()
        self.project = projects.create(self.tmp / "00-projects", "demo", "real", ["es", "en"])
        self.shared = self.project / ".project" / "a-harness"
        (self.shared / "cache").mkdir(parents=True)
        (self.shared / "cache" / "same.json").write_text("{}")
        for code in ("es", "en"):
            folder = self.project / code / "a-harness"
            folder.mkdir(parents=True)
            make_link(folder / "out", self.shared)

    def snapshot(self):
        return sorted((str(p.relative_to(self.project)), p.is_dir()) for p in self.project.rglob("*"))

    def test_every_link_is_listed_and_nothing_is_changed(self):
        before = self.snapshot()
        report = shared.separate(self.registry, self.project)
        self.assertEqual([("link", "es"), ("link", "en")], sorted([(s, p.parts[-3]) for p, s in report], reverse=True))
        self.assertEqual(before, self.snapshot())
        self.assertTrue(shared._is_link(self.project / "es" / "a-harness" / "out"))
        self.assertTrue((self.shared / "cache" / "same.json").is_file())

    def test_only_the_named_discipline_is_listed(self):
        self.assertEqual([], shared.separate(self.registry, self.project, "no-such-discipline"))

    def test_a_project_without_links_reports_nothing(self):
        for code in ("es", "en"):
            os.rmdir(self.project / code / "a-harness" / "out")
        self.assertEqual([], shared.separate(self.registry, self.project))


if __name__ == "__main__":
    unittest.main()
