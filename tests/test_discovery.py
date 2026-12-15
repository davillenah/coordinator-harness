"""Engineering discovery: the rule base of knowledge/discovery evaluated on the facts of a project."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from coordinator import cli, discovery
from coordinator.registry import CoordinatorError

SCENARIOS = sorted((discovery.FOLDER / "scenarios").glob("sc_*.json"))


def scenario(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    facts = discovery.Facts(data["facts"])
    return data, facts, discovery.evaluate(facts, discovery.Rules(), data.get("threshold_fixtures"))


class ScenarioTest(unittest.TestCase):
    """The scenarios are the oracle (pending the owner's confirmation, OD-20)."""

    def test_there_are_six_scenarios(self):
        self.assertEqual(len(SCENARIOS), 6)

    def test_classification(self):
        for path in SCENARIOS:
            data, _, result = scenario(path)
            with self.subTest(scenario=path.stem):
                self.assertEqual(result.label, data["expected"]["classification"])

    def test_state_of_every_listed_discipline(self):
        for path in SCENARIOS:
            data, _, result = scenario(path)
            for discipline, state in data["expected"]["disciplines"].items():
                with self.subTest(scenario=path.stem, discipline=discipline):
                    self.assertEqual(result.state(discipline), state)

    def test_expected_blocking_facts_are_reported(self):
        for path in SCENARIOS:
            data, facts, result = scenario(path)
            with self.subTest(scenario=path.stem):
                self.assertLessEqual(set(data["expected"].get("blocking_facts", [])), set(result.missing(facts, True)))

    def test_gates_and_findings(self):
        for path in SCENARIOS:
            data, _, result = scenario(path)
            expected = data["expected"]
            with self.subTest(scenario=path.stem):
                if "gates" in expected:
                    self.assertEqual(set(result.gates), set(expected["gates"]))
                if "contradictions" in expected:
                    found = result.contradictions | discovery.input_findings(data.get("inputs", []))
                    self.assertEqual(found, set(expected["contradictions"]))


    def test_every_expected_chain_is_a_path_of_the_plan(self):
        rules = discovery.Rules()
        for path in SCENARIOS:
            data, _, result = scenario(path)
            ordered = discovery.plan(result, rules)
            found = discovery.chains(ordered, rules)
            for chain in data["expected"].get("chains", []):
                with self.subTest(scenario=path.stem, chain=chain):
                    self.assertTrue(any(_is_subpath(chain, f) for f in found))
                    self.assertEqual(sorted(chain, key=ordered.index), chain)


def _is_subpath(chain, path):
    return any(path[i:i + len(chain)] == chain for i in range(len(path) - len(chain) + 1))


class SemanticsTest(unittest.TestCase):
    def test_a_conflicted_fact_counts_as_missing(self):
        facts = discovery.Facts([{"key": "a.b", "status": "given", "values": [1, 2]}, {"key": "c.d", "status": "unknown", "value": 3}])
        self.assertTrue(facts.conflict("a.b"))
        self.assertFalse(facts.present("a.b"))
        self.assertFalse(facts.present("c.d"))

    def test_the_strongest_state_wins_and_an_unset_discipline_is_excluded(self):
        result = discovery.Result()
        discovery._apply({"do": "conditional", "discipline": "x"}, "R1", result)
        discovery._apply({"do": "activate", "discipline": "x"}, "R2", result)
        discovery._apply({"do": "limited", "discipline": "x"}, "R3", result)
        self.assertEqual((result.state("x"), result.reasons["x"]), ("core", ["R1", "R2", "R3"]))
        self.assertEqual(result.state("y"), "excluded")

    def test_a_threshold_without_value_fails_only_when_its_fact_is_present(self):
        rules = discovery.Rules()
        rule = [r for r in rules.entries if "above" in json.dumps(r["when"])][0]
        key, threshold = rule["when"]["fact"], rule["when"]["above"]
        discovery.evaluate(discovery.Facts([]), rules)
        with self.assertRaisesRegex(CoordinatorError, threshold):
            discovery.evaluate(discovery.Facts([{"key": key, "status": "given", "value": 33000}]), rules)
        result = discovery.evaluate(discovery.Facts([{"key": key, "status": "given", "value": 33000}]), rules, {threshold: 1000})
        self.assertIn(rule["id"], result.fired)


FACTS = [{"key": "structure.exists", "status": "given", "value": "yes"}, {"key": "objective.type", "status": "given", "value": "photovoltaic generation"}]


class ReportTest(unittest.TestCase):
    def test_report_in_each_language(self):
        rules = discovery.Rules()
        es, en = discovery.report(FACTS, [], rules, "es"), discovery.report(FACTS, [], rules, "en")
        self.assertEqual(es[0], "Clasificación: retrofit_existing_asset_new_generation")
        self.assertEqual(en[0], "Classification: retrofit_existing_asset_new_generation")
        self.assertIn("Datos que bloquean:", es)
        self.assertIn("Blocking facts:", en)
        self.assertTrue(any("Indique: ubicación del sitio." in line for line in es))
        self.assertTrue(any("Please provide: site location." in line for line in en))

    def test_the_command_reads_a_facts_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "facts.json"
            path.write_text(json.dumps({"facts": FACTS, "inputs": [{"name": "plan", "readable": False}]}), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(cli.main(["discover", str(path), "--language", "en"]), 0)
        self.assertIn("Findings: unreadable_input", out.getvalue())

    def test_a_project_without_facts_says_where_to_write_them(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(CoordinatorError, "facts.json"):
            discovery.facts_of(tmp)


if __name__ == "__main__":
    unittest.main()
