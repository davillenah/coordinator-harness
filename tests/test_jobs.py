"""The job of a project: the coordinator keeps where it is and gives it to each harness; it never writes in it."""
import contextlib
import io
import json

from coordinator import cli, jobs, projects
from coordinator.registry import CoordinatorError
from tests.fakes import FakeHarnessRunner, Guard
from tests.test_ownership import OwnershipBase


class JobTest(OwnershipBase):
    def setUp(self):
        super().setUp()
        self.job = self.tmp / "client" / "job-es"
        jobs.set_job(self.project, self.job, "es")

    def watched(self, action):
        """Run ``action`` with every discipline folder and the job watched: the coordinator may write in none."""
        Guard.watch(*self.guarded_folders())
        try:
            result = action()
        finally:
            violations = Guard.stop()
        self.assertEqual(violations, [])
        return result

    def guarded_folders(self):
        return [*self.guarded, self.tmp / "client"]


class RecordTheJobTest(JobTest):
    def test_the_job_of_a_language_is_kept_in_the_project_file(self):
        data = json.loads((self.project / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(data["jobs"], {"es": str(self.job.resolve())})
        self.assertEqual(jobs.jobs_of(self.project), {"es": self.job.resolve()})

    def test_a_project_with_several_languages_needs_the_language(self):
        with self.assertRaisesRegex(CoordinatorError, "--language"):
            jobs.set_job(self.project, self.tmp / "other")
        with self.assertRaisesRegex(CoordinatorError, "no language 'fr'"):
            jobs.set_job(self.project, self.tmp / "other", "fr")

    def test_a_project_with_one_folder_needs_no_language(self):
        single = projects.create(self.tmp / "00-projects", "single", "real")
        self.assertEqual(jobs.set_job(single, self.tmp / "single-job")[0], "")

    def test_the_job_cannot_be_inside_the_project(self):
        with self.assertRaisesRegex(CoordinatorError, "cannot be inside the project"):
            jobs.set_job(self.project, self.project / "es" / "delivery", "es")

    def test_a_project_without_a_job_is_told_how_to_record_it(self):
        bare = projects.create(self.tmp / "00-projects", "bare", "real")
        with self.assertRaisesRegex(CoordinatorError, "job <project> <folder>"):
            jobs.layout(self.registry, bare, self.runner)


class EachHarnessWritesItsOwnPartTest(JobTest):
    def test_layout_then_publish_then_issue_go_through_each_harness(self):
        steps = self.watched(lambda: jobs.layout(self.registry, self.project, self.runner))
        self.assertEqual([(s.language, s.discipline, s.state) for s in steps],
                         [("es", "a-harness", "done"), ("es", "b-harness", "done")])
        self.assertTrue((self.job / "02_Editables").is_dir())
        steps = self.watched(lambda: jobs.publish(self.registry, self.project, True, self.runner))
        self.assertEqual({s.state for s in steps}, {"done"})
        self.assertTrue((self.job / "02_Editables" / "a-harness.md").is_file())
        steps = self.watched(lambda: jobs.issue(self.registry, self.project, "1", "T-U-SO", True, True, self.runner))
        self.assertEqual({s.state for s in steps}, {"done"})
        self.assertTrue((self.job / "03_Entregables" / "Rev_1").is_dir())

    def test_the_job_and_the_options_are_given_on_the_command_line(self):
        jobs.layout(self.registry, self.project, self.runner)
        jobs.publish(self.registry, self.project, True, self.runner)
        jobs.issue(self.registry, self.project, "2", "T-U-SO", True, True, self.runner)
        made = [c[2:] for c in self.runner.calls if c[2] in ("layout", "run", "issue") and "--help" not in c]
        job = str(self.job.resolve())
        self.assertIn(["layout", job, "--lang", "es"], made)
        run = next(c for c in made if c[0] == "run")
        self.assertEqual(run[2:], ["--job", job, "--lang", "es", "--offline"])
        self.assertTrue(run[1].endswith("a-harness"))
        issue = next(c for c in made if c[0] == "issue")
        self.assertEqual(issue[2:], ["--job", job, "--rev", "2", "--code", "T-U-SO", "--preliminary", "--no-office"])

    def test_only_the_languages_with_a_job_are_called(self):
        jobs.layout(self.registry, self.project, self.runner)
        made = [c for c in self.runner.calls if c[2] == "layout" and "--help" not in c]
        self.assertTrue(made)
        self.assertTrue(all(str(self.project / "en") not in " ".join(c) for c in made))

    def test_a_harness_of_an_earlier_version_is_skipped_and_named(self):
        old = FakeHarnessRunner(handoff=self.runner.handoff, job=False)
        steps = jobs.layout(self.registry, self.project, old)
        self.assertEqual({s.state for s in steps}, {"skipped"})
        self.assertIn("does not offer `layout`", steps[0].detail)
        self.assertEqual(jobs.publish(self.registry, self.project, runner=old)[0].state, "skipped")

    def test_a_harness_that_fails_is_reported_with_its_own_message_and_the_others_go_on(self):
        steps = jobs.publish(self.registry, self.project, runner=self.runner)  # the job folder is not created yet
        self.assertEqual([s.state for s in steps], ["failed", "failed"])
        self.assertIn("does not exist", steps[0].detail)


class CommandLineTest(JobTest):
    def command(self, *arguments):
        output = io.StringIO()
        registry = self.tmp / "harnesses.json"
        data = json.loads(registry.read_text(encoding="utf-8"))
        data["projects"] = "00-projects"
        registry.write_text(json.dumps(data), encoding="utf-8")
        with contextlib.redirect_stdout(output):
            code = cli.main(["--registry", str(registry), "--workspace", str(self.tmp), *arguments])
        return code, output.getvalue()

    def test_the_recorded_jobs_are_shown(self):
        code, said = self.command("job", "demo")
        self.assertEqual(code, 0)
        self.assertIn(f"job es: {self.job.resolve()}  (not created yet: layout)", said)

    def test_a_job_is_recorded_from_the_command_line(self):
        code, said = self.command("job", "demo", str(self.tmp / "client" / "job-en"), "--language", "en")
        self.assertEqual(code, 0)
        self.assertIn("job en:", said)
        self.assertEqual(set(jobs.jobs_of(self.project)), {"es", "en"})


class ProjectsFolderUnderVersionControlTest(OwnershipBase):
    def test_hidden_folders_of_the_projects_folder_are_not_projects(self):
        (self.tmp / "00-projects" / ".git").mkdir()
        names = [row[0] for row in projects.listing(self.tmp / "00-projects", self.registry, self.runner)]
        self.assertEqual(names, ["demo"])
