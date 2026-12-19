"""CHG-051: one delivery check: held documents, XREFs and forbidden words in the job, and each harness's own check."""
import json
import zipfile

from coordinator import delivery, jobs, projects
from tests.test_jobs import JobTest

BOUND = "0\nSECTION\n2\nBLOCKS\n0\nBLOCK\n2\nTITLE\n70\n0\n0\nENDBLK\n0\nENDSEC\n0\nEOF\n"
LINKED = "0\nSECTION\n2\nBLOCKS\n0\nBLOCK\n2\nBASE\n70\n4\n1\nbase.dwg\n0\nENDBLK\n0\nENDSEC\n0\nEOF\n"


class DeliveryCheckTest(JobTest):
    def forbid(self, *words):
        meta = self.project / projects.PROJECT_FILE
        data = json.loads(meta.read_text(encoding="utf-8"))
        data["delivery_check"] = {"forbidden_words": list(words)}
        meta.write_text(json.dumps(data), encoding="utf-8")

    def test_a_clean_job_passes_and_every_harness_is_asked(self):
        jobs.layout(self.registry, self.project, self.runner)
        (self.job / "plan.dxf").write_text(BOUND, encoding="utf-8")
        steps, found = self.watched(lambda: jobs.delivery_check(self.registry, self.project, self.runner))
        self.assertEqual(found, [])
        self.assertEqual({(s.discipline, s.state) for s in steps}, {("a-harness", "done"), ("b-harness", "done")})
        asked = [c[2:] for c in self.runner.calls if c[2] == "delivery-check" and "--help" not in c]
        self.assertEqual(asked[0][2:4], ["--job", str(self.job.resolve())])

    def test_xref_word_and_held_document_are_found(self):
        jobs.layout(self.registry, self.project, self.runner)
        self.forbid("Acme", "Zeta Cables")
        (self.job / "plan.dxf").write_text(LINKED, encoding="utf-8")
        (self.job / "memo.md").write_text("Cables by zeta cables, rated 1 kV. Acmeless is fine.", encoding="utf-8")
        with zipfile.ZipFile(self.job / "list.xlsx", "w") as box:
            box.writestr("xl/sharedStrings.xml", "<t>ACME tray</t>")
        (self.job / "~$memo.docx").write_text("", encoding="utf-8")
        (self.job / "overlap.txt").write_text("", encoding="utf-8")
        steps, found = jobs.delivery_check(self.registry, self.project, self.runner)
        got = sorted((f.check, f.path.name, f.detail.split(" ")[-1]) for f in found)
        self.assertEqual(got, [("open", "memo.docx", "~$memo.docx)"), ("word", "list.xlsx", "'Acme'"),
                               ("word", "memo.md", "Cables'"), ("xref", "plan.dxf", "it")])
        self.assertEqual({s.state for s in steps}, {"failed"})
        self.assertIn("two texts overlap", steps[0].detail)

    def test_the_block_flags_tell_an_external_reference(self):
        self.assertEqual(delivery.xrefs(LINKED), ["BASE"])
        self.assertEqual(delivery.xrefs(BOUND), [])
