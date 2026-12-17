"""The repository rules that can be checked mechanically."""
import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_privacy_tool():
    spec = importlib.util.spec_from_file_location("check_privacy", ROOT / "tools" / "check_privacy.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PrivateFoldersTest(unittest.TestCase):
    def test_private_folders_are_ignored(self):
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").split()
        self.assertLessEqual({"00-projects/", "CLAUDE.local.md", ".project/", "simulations/"}, set(ignored))


class PrivacyTest(unittest.TestCase):
    def setUp(self):
        self.tool = load_privacy_tool()

    def test_project_files_and_documents_are_refused(self):
        found = self.tool.violations({"00-projects/x/a.json": "", "docs/plan.PDF": "", "src/a.py": "",
                                      "mailbox/.gitkeep": ""}, [])
        self.assertEqual(["docs/plan.PDF", "00-projects/x/a.json"], sorted((line.split(":")[0] for line in found), reverse=True))

    def test_project_ids_are_found_as_whole_words(self):
        found = self.tool.violations({"docs/a.md": "see my-private-job here", "docs/b.md": "my-private-jobs"}, ["my-private-job"])
        self.assertEqual(1, len(found))
        self.assertIn("docs/a.md", found[0])

    def test_terms_come_from_the_project_folders(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "job-one").mkdir()
            (Path(folder) / "job-one" / "private-terms.json").write_text('["Some Client"]')
            self.assertEqual(["Some Client", "job-one"], self.tool.private_terms(folder))

    def test_hidden_folders_are_not_projects(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / ".git").mkdir()
            (Path(folder) / "job-one").mkdir()
            self.assertEqual(["job-one"], self.tool.private_terms(folder))


class AgileDocumentsTest(unittest.TestCase):
    def test_identifiers_are_unique_and_every_sprint_item_exists(self):
        backlog = (ROOT / "docs" / "agile" / "PRODUCT_BACKLOG.md").read_text(encoding="utf-8")
        identifiers = re.findall(r"^\| ((?:US|CHG)-#?\d+) \|", backlog, re.M)
        self.assertTrue(identifiers)
        self.assertEqual(len(identifiers), len(set(identifiers)))
        sprint = (ROOT / "docs" / "agile" / "SPRINT_BACKLOG.md").read_text(encoding="utf-8")
        for item in re.findall(r"\] ((?:US|CHG)-#?\d+)", sprint):
            self.assertIn(item, identifiers)


class AgentsTest(unittest.TestCase):
    def test_every_agent_and_skill_has_a_name_and_description(self):
        files = list((ROOT / ".claude" / "agents").rglob("*.md")) + list((ROOT / ".claude" / "skills").rglob("SKILL.md"))
        self.assertGreaterEqual(len(files), 6)
        for path in files:
            with self.subTest(path=path.name):
                head = path.read_text(encoding="utf-8").split("---")[1]
                self.assertRegex(head, r"name: \S+")
                self.assertRegex(head, r"description: \S+")

    def test_roster_in_the_documentation_names_every_agent(self):
        text = (ROOT / "docs" / "agents.md").read_text(encoding="utf-8")
        for path in (ROOT / ".claude" / "agents").rglob("*.md"):
            self.assertIn(f"`{path.stem}`", text)


class SprintLogFragmentsTest(unittest.TestCase):
    """Each sprint log entry is its own file, so sessions on several computers never edit the same one."""

    def test_every_entry_is_a_dated_file_with_a_heading(self):
        folder = ROOT / "docs" / "agile" / "sprint-log"
        for path in folder.glob("*"):
            self.assertRegex(path.name, r"^\d{4}-\d{2}-\d{2}-\d{4}-[a-z0-9-]+\.md$")
            self.assertRegex(path.read_text(encoding="utf-8"), r"^## \d{4}-\d{2}-\d{2}: ")

    def test_no_two_decision_records_share_a_number(self):
        numbers = [p.name[:4] for p in (ROOT / "docs" / "adr").glob("[0-9][0-9][0-9][0-9]-*.md")]
        self.assertEqual(len(numbers), len(set(numbers)))


if __name__ == "__main__":
    unittest.main()
