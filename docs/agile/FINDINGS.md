# Findings

Technical discoveries. IDs are never reused.

## FND-001 GitHub repositories use the SHA-256 object format
Date 2026-12-07. The remotes created for these harnesses advertise `object-format=sha256`; a SHA-1 local repository is
refused (`the receiving end does not support this repository's hash algorithm`). Local repositories are created with
`git init --object-format=sha256`.

## FND-002 Windows junctions for shared hidden folders
Date 2026-12-07. `mklink /J` needs no administrator rights and its output is not UTF-8; `shared.py` decodes it with
replacement. A copy of a project made with `cp -r` duplicates the content instead of the link.

## FND-003 The coordinator catalog ignores `optional` and `may_omit` of a profile
Date 2026-12-08. `Harness.catalog()` reads only `outputs` of each profile as text. pv publishes `structure.posts`, `wind.zones` and four more names through `optional` (CHG-159, CHG-101) and `may_omit` (CHG-188) keys that the reader never sees: `ask` answers `unpublished` for `structure.posts` although pv publishes it when declared. Found reviewing ADR 0007 (text reading of profiles, I-08). Not corrected: it needs a decision on how the coordinator learns the names a harness can publish (ADR 0005 and 0007), not another text reader.

## FND-004 The discovery scenarios disagree with the rule base in two places
Date 2026-12-14. The expected results of the scenarios (pending the owner's confirmation, OD-20) were written before the
rule base settled. Scenarios 2 and 4 do not list `earthing.scheme` as blocking, although rule R-MIS-007 asks for it
whenever earthing is core, and scenario 3 lists only three blocking facts where the rules ask for sixteen. The tests
therefore check that every expected blocking fact is reported, not that the lists are equal. Scenario 3 also meets
three classification rules: the engine names the project by the last one of the rule base (the broader class).

## FND-005 The readiness of a discipline has no rule behind it
Date 2026-12-14. The old documents name the three answers (ready, partially ready, blocked) but no rule gives them, and
the readiness the scenarios expect follows no single definition: three candidates (by missing facts and their tier, by
blocking facts, by dependencies on other disciplines) match 14, 15 and 18 of the 37 expected values. Readiness is left
out until the owner states the rule; the engine does not guess it.
