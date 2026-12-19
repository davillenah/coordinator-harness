"""CHG-052: a project log that several sessions write at once without taking the same identifier."""
import datetime
import tempfile
import unittest
from pathlib import Path

from coordinator import projectlog
from coordinator.registry import CoordinatorError

NOW = datetime.datetime(2026, 12, 19, 9, 30, 5)


class LogTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.project = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_two_entries_in_the_same_second_get_two_identifiers(self):
        first = projectlog.add(self.project, "error", "tray over a duct", now=NOW)
        second = projectlog.add(self.project, "error", "label on a label", now=NOW)
        self.assertEqual((first.stem, second.stem), ("E-20261219-093005", "E-20261219-093005-2"))
        self.assertEqual([e["title"] for e in projectlog.entries(self.project)], ["tray over a duct", "label on a label"])

    def test_pending_items_stay_open_until_an_entry_closes_them(self):
        asked = projectlog.add(self.project, "pending", "confirm the busway capacity", now=NOW).stem
        projectlog.add(self.project, "pending", "send the unit data sheets", now=NOW + datetime.timedelta(seconds=1))
        self.assertEqual(len(projectlog.pending(self.project)), 2)
        projectlog.add(self.project, "decision", "busway 400 A confirmed", "the client answered", closes=[asked],
                       now=NOW + datetime.timedelta(minutes=1))
        self.assertEqual([e["title"] for e in projectlog.pending(self.project)], ["send the unit data sheets"])
        decision = projectlog.entries(self.project)[-1]
        self.assertEqual((decision["closes"], decision["body"]), ([asked], "the client answered"))

    def test_inputs_are_checked(self):
        with self.assertRaises(CoordinatorError):
            projectlog.add(self.project, "gossip", "x")
        with self.assertRaises(CoordinatorError):
            projectlog.add(self.project, "note", "two\nlines")
        self.assertEqual(projectlog.entries(self.project / "none"), [])


if __name__ == "__main__":
    unittest.main()
