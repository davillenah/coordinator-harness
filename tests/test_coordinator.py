import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from coordinator import envelope, forms, projects, shared, questions, router, structure, sync
from coordinator.registry import CoordinatorError, Registry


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
                    "handoff_dir": "out", "profiles_dir": "handoffs"} for n in ("a-harness", "b-harness")}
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
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        source, target = self.registry.get("a-harness"), self.registry.get("b-harness")
        destination, names, changed = router.route(source, target, project, "b", self.tmp / "mailbox", runner)
        self.assertEqual(["array.tilt"], names)
        self.assertTrue(destination.is_file())
        self.assertEqual("a-harness-to-b-harness", destination.parent.name)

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
        self.assertEqual([("demo", "fictitious", ["a-harness"])], projects.listing(root, self.registry))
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

        def runner(command, cwd, capture_output, text):
            out = self.folder / "a-harness" / "out"
            out.mkdir(exist_ok=True)
            (out / "b.json").write_text(json.dumps(self.envelope))
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        self.runner = runner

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
        discipline, found = questions.requests_of_exchange(file)
        self.assertEqual(("a-harness", [request]), (discipline, found))

    def test_project_questions_are_resolved(self):
        folder = self.tmp / "00-projects" / "demo"
        build = folder / "a-harness" / "out"
        build.parent.mkdir(parents=True)
        build.mkdir()
        (build.parent / "exchange.json").write_text(json.dumps({"discipline": "a-harness", "modules": [
            {"requests": [{"name": "fire.access_width", "from_discipline": "b-harness", "reason": "x"}]}]}))
        rows = questions.ask_project(folder, self.registry)
        self.assertEqual([("a-harness", "answerable")], [(who, a.status) for who, a in rows])


class LanguagesAndFormsTest(RegistryAndRouteTest):
    NUMBER = {"id": "q1", "label": "Largo", "type": "number", "path": "x.y", "status": "open"}
    TEXT = {"id": "q2", "label": "Nota", "type": "text", "path": "x.z", "status": "open"}

    def setUp(self):
        super().setUp()
        spec = json.loads((self.tmp / "harnesses.json").read_text())
        spec["harnesses"]["a-harness"]["questionnaire_dir"] = "questionnaire"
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
        self.calls = []
        self.runner = lambda command, **k: self.calls.append(command) or SimpleNamespace(returncode=0, stdout="applied", stderr="")

    def page(self, *parts):
        return self.project.joinpath(*parts).read_text(encoding="utf-8")

    def test_listing_shows_each_language(self):
        self.assertEqual([("demo", "real", ["es/a-harness", "en/a-harness"])], projects.listing(self.root, self.registry))

    def test_exchange_is_per_language_folder(self):
        path = self.project / "en" / "a_folder"
        self.assertEqual((self.project / "en").resolve() / "exchange", projects.mailbox_for(self.root, path, self.tmp))

    def test_forms_sit_at_the_roots_and_each_holds_one_language(self):
        written = forms.build(self.registry, self.project, [("en/b-harness", "fire.x", "unpublished"), ("es/b-harness", "fire.y", "unpublished")])
        names = sorted(str(p.relative_to(self.project)).replace("\\", "/") for p in written)
        self.assertEqual(["en/a_folder/form.html", "en/multidisciplinary-form.html",
                          "es/a_folder/formulario.html", "es/formulario-multidisciplinario.html"], names)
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
        forms.build(self.registry, self.project)
        done = json.loads(self.page("es", "formulario-multidisciplinario.html").split("const D = ")[1].split(";" + chr(10) + "const lang")[0])
        marks = done["sections"][0]["done"]
        self.assertEqual({"value": 5}, marks["q1"])
        self.assertEqual({"value": None}, marks["q2"])
        self.assertIn("YA FUE CONTESTADO", self.page("es", "formulario-multidisciplinario.html"))
        self.assertIn("ALREADY ANSWERED", self.page("en", "multidisciplinary-form.html"))

    def test_texts_stay_in_their_language_and_numbers_are_mirrored(self):
        file = self.tmp / "answers.json"
        file.write_text(json.dumps({"a_folder": {"q1": 5, "q2": "free text"}}))
        forms.apply_answers(self.registry, self.project, "en", file, self.runner)
        own = json.loads((self.project / "en" / "a_folder" / "questionnaire" / "answers.json").read_text())
        other = json.loads((self.project / "es" / "a_folder" / "questionnaire" / "answers.json").read_text())
        self.assertEqual({"q1": 5, "q2": "free text"}, own)
        self.assertEqual({"q1": 5}, other)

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


class SharedFolderTest(RegistryAndRouteTest):
    def setUp(self):
        super().setUp()
        self.project = projects.create(self.tmp / "00-projects", "demo", "real", ["es", "en"])
        for code in ("es", "en"):
            folder = self.project / code / "a-harness"
            (folder / "out" / "cache").mkdir(parents=True)
            (folder / "project.json").write_text("{}")
            (folder / "out" / "cache" / "same.json").write_text("{}")
        (self.project / "en" / "a-harness" / "out" / "only-en.json").write_text("{}")

    def test_hidden_folder_is_kept_once_and_linked_from_each_language(self):
        report = shared.share(self.registry, self.project)
        self.assertEqual(["moved", "moved"], [state for _, state in report])
        target = self.project / ".project" / "a-harness"
        self.assertTrue((target / "cache" / "same.json").is_file())
        self.assertTrue((target / "only-en.json").is_file())
        for code in ("es", "en"):
            link = self.project / code / "a-harness" / "out"
            self.assertEqual(target.resolve(), link.resolve())
            self.assertTrue((link / "only-en.json").is_file())

    def test_second_run_changes_nothing(self):
        shared.share(self.registry, self.project)
        self.assertEqual(["ok", "ok"], [state for _, state in shared.share(self.registry, self.project)])

    def test_differing_content_is_never_overwritten(self):
        (self.project / "es" / "a-harness" / "out" / "x.json").write_text("1")
        (self.project / "en" / "a-harness" / "out" / "x.json").write_text("2")
        with self.assertRaises(CoordinatorError):
            shared.share(self.registry, self.project)
        self.assertEqual("2", (self.project / "en" / "a-harness" / "out" / "x.json").read_text())


if __name__ == "__main__":
    unittest.main()
