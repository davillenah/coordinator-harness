"""The complete list of requirements of every harness (CHG-047), read from files of fake harnesses."""
import json
import tempfile
import unittest
from pathlib import Path

from coordinator import requirements
from coordinator.registry import Harness, Registry


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data) if not isinstance(data, str) else data, encoding="utf-8")


def fake(root, hid, modules, handoffs=None, pipeline=""):
    base = root / hid
    write(base / "harness.py", "")
    write(base / "src" / "pkg" / "core" / "pipeline.py", pipeline)
    write(base / "contract.py", 'CONTRACT_VERSION = "1.0"\n')
    for m in modules:
        write(base / "src" / "pkg" / "modules" / m["id"] / "manifest.json", m)
        write(base / "schemas" / "inputs" / f"{m['id']}.schema.json",
              {"type": "object", "properties": {"rows": {"type": "array", "items": {"type": "object", "properties": {
                  "id": {"type": "string"}, "kw": {"type": "number"}}}}, "phase": {"type": "string"}}})
    for consumer, outputs in (handoffs or {}).items():
        write(base / "handoffs" / f"{consumer}.json", {"consumer": consumer, "outputs": outputs})
    return Harness(hid, hid.split("-")[0], base, "harness.py", "contract.py", "handoffs")


class RequirementsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        lv = fake(root, "lv-harness", [
            {"id": "loads", "title": "Loads", "question": "Which loads?", "requires": [], "publishes": ["loads.circuits"]},
            {"id": "feeders", "title": "Feeders", "requires": ["loads.circuits", "design.criteria"],
             "optional": ["site.ambient"], "publishes": ["feeders.sections"]}], {"cad-bim": ["feeders.sections"]})
        dwg = fake(root, "dwg-harness", [
            {"id": "routing", "title": "Routing", "requires": ["feeders.sections", "building.levels", "system.type",
                                                               "installation.mounting"], "publishes": []}],
            pipeline='SYSTEM_TYPE = "system.type"  # given by the project, published by no module\n'
                     'PREFIX = "installation."  # values given by the project when it describes its installation\n'
                     'OTHER = "site.ambient"  # read from a file\n')
        self.catalogue = requirements.collect(Registry([lv, dwg]))

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_module_with_its_question_data_and_input_fields(self):
        feeders = self.catalogue["harnesses"]["lv-harness"]["modules"][0]
        self.assertEqual(feeders["id"], "feeders")
        self.assertEqual(feeders["requires"], ["loads.circuits", "design.criteria"])
        self.assertEqual(feeders["inputs"], {"rows[]": "object", "rows[].id": "string", "rows[].kw": "number", "phase": "string"})
        self.assertEqual(self.catalogue["harnesses"]["lv-harness"]["handoffs"], {"cad-bim": ["feeders.sections"]})

    def test_who_publishes_and_who_needs_each_datum_across_harnesses(self):
        data = self.catalogue["data"]
        self.assertEqual(data["feeders.sections"]["published_by"], ["lv-harness/feeders"])
        self.assertEqual(data["feeders.sections"]["required_by"], ["dwg-harness/routing"])
        self.assertEqual(data["feeders.sections"]["handed_to"], ["lv-harness -> cad-bim"])
        self.assertEqual(data["site.ambient"]["optional_for"], ["lv-harness/feeders"])

    def test_gaps_are_data_required_and_published_by_nobody(self):
        self.assertEqual(self.catalogue["gaps"], ["building.levels", "design.criteria"])
        self.assertEqual(self.catalogue["totals"], {"harnesses": 2, "modules": 3, "inputs": 12, "data": 7, "gaps": 2})

    def test_data_given_by_the_project_are_not_gaps(self):
        self.assertEqual(self.catalogue["harnesses"]["dwg-harness"]["project_given"], ["installation.", "system.type"])
        self.assertEqual(self.catalogue["harnesses"]["lv-harness"]["project_given"], [])
        self.assertEqual(self.catalogue["data"]["system.type"]["given_by_project"], ["dwg-harness"])
        self.assertEqual(self.catalogue["data"]["installation.mounting"]["given_by_project"], ["dwg-harness"])
        self.assertIn("- `system.type`: for dwg-harness", requirements.markdown(self.catalogue))

    def test_the_readable_list_names_gaps_harnesses_and_modules(self):
        text = requirements.markdown(self.catalogue)
        self.assertIn("- `building.levels`: required by dwg-harness/routing", text)
        self.assertIn("## lv-harness (lv)", text)
        self.assertIn("  - question: Which loads?", text)
        self.assertIn("- handover to **cad-bim**: feeders.sections", text)

    def test_input_fields_stop_at_the_depth_limit(self):
        deep = {"type": "object", "properties": {"a": {"type": "object", "properties": {"b": {"type": "object", "properties": {
            "c": {"type": "object", "properties": {"d": {"type": "object", "properties": {"e": {"type": "object", "properties": {
                "f": {"type": "string"}}}}}}}}}}}}}
        self.assertNotIn("a.b.c.d.e.f", requirements.fields(deep))


if __name__ == "__main__":
    unittest.main()
