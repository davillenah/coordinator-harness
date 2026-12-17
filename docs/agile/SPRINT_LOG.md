# Sprint log

Entries up to 2026-12-17. Every later entry is its own file in `sprint-log/`; `python tools/sprint_log.py` prints the whole log.

## 2026-12-07: first publication
Registry, routing, questions, projects with languages, forms, shared hidden folder and the structure check, with 66
tests. Published to the repository with the SHA-256 object format (FND-001). The coordinator received the same
infrastructure as the domain harnesses (agents `developer`, `auditor`, `verifier`, three skills, rules, hooks, CI,
privacy check, agile documents) and is checked by `structure` against the common tier.

## 2026-12-08: registry of the 14 modules and hub design
The 14 `291-*-module` harnesses were added to `harnesses.json` (`check`: 16 harnesses, contract major 1, 84 tests green).
Design phase for Project → Coordinator → Harnesses: spec `docs/specs/target-architecture-hub.md`, ADRs 0004-0009 (proposed), backlog
`US-011`..`US-019`, `CHG-011`..`CHG-013` here, pv `CHG-173`..`CHG-179`, modeler3d `CHG-042`..`CHG-048`. No code, contract or test changed.

## 2026-12-08: ownership, steps 1 and 2
The coordinator no longer writes inside a harness (`import`, `questionnaire apply --answers`) and no longer names a harness's
internal files or folders (`show`, the `written:` line of `handoff`); `separate` only reports. Registry keys `handoff_dir`
and `questionnaire_dir` are gone (old registries still load). 97 tests, `tests/test_ownership.py` guards both directions;
the 16 harnesses gained the three commands with their own tests. I-08 stays open by decision (CHG-014). Steps 3 and 4 wait for approval.

## 2026-12-08: Project 01 to PV to Modeler3D, run end to end on a synthetic copy
Sync (24 outputs), import, run and export of the 3D project: `.sc`, `.ifc`, `.bimc` and `.step` are written. Checked against the handover: 1156 tables in each format; every table position of `.sc` and `.ifc` equals `layout.placements`; tilt 30 degrees; the 589.4 kW of the PV warning is the cold clear peak, not the nominal 520.2 kWp. No discrepancy and no unpublished required datum. Remaining gap: `structure.posts` is requested by modeler3d and not published, so the model holds the tables without supports (pv CHG-101 and CHG-164). It needs a new published output with engineering values, so it waits for a decision.

## 2026-12-08: other mountings through PV and Modeler3D
Synthetic copies of the six examples run with the invented radiation of the tests. Commercial flat roof (272 tables, 10 deg), residential pitched roof (16, 25 deg) and ground (204, 30 deg) give the `cad-bim` handover (24 outputs) and, through modeler3d, `.sc`, `.ifc`, `.bimc` and `.step`: same number of tables in the four formats, `.sc` positions equal to `layout.placements`, tilt equal to `array.tilt`. Carport, ground tracker and rural off-grid roof stop at the handover (`nobody publishes` the inverter, string and feeder data, or the placements of a tracker): they have no electrical or placement method yet (pv CHG-030, CHG-071). Closing it needs new engineering methods or optional outputs in the `cad-bim` profile, so it waits for a decision.

## 2026-12-08: ADR 0004 accepted as a direction
Accepted with changes by the user: gateway between harnesses kept; sole reader, sole writer and no harness owning the project are objectives of ADR 0006 and 0008; versioning, planning, staleness and central storage left to the ADR that implements them; success criterion added (the coordinator detects a stale consumed result). Status ACCEPTED (DIRECTIONAL), no implementation.

## 2026-12-08: ADR 0005 accepted as a direction
Accepted with changes by the user: data names, not disciplines; the catalog keeps only name, aliases, producers and consumers; `consumes` and `produces` derived from existing declarations; no renaming (aliases); neutral examples; consumer-named profiles stay; success criterion (detect consumed data without producer, produced data without consumer and ambiguity before the run, reference case `structure.posts`); `from_discipline` kept; minimum implementation is variant B (`consumes`, `produces`, consistency check). Status ACCEPTED (DIRECTIONAL), no implementation.

## 2026-12-08: ADR 0006 accepted as a direction
Accepted with changes by the user: principles kept; the coordinator writing `project.json`, sole ownership of inputs and hidden folders as private cache are not commitments; `.pvharness`, `.modeler3d`, the layout and the existing commands stay in force; inputs and artefacts left to later ADRs; success criterion (a new harness does not depend on `../exchange/...` nor on sibling folder names); preferred ways B and D, not C. Status ACCEPTED (DIRECTIONAL), no migration.

## 2026-12-08: ADR 0007 split; 0007A accepted as a direction, 0007B deferred
0007A (`capabilities`: contract version, `consumes`, `produces`; not an envelope; own schema and version; derived from existing declarations; coordinator keeps the current mechanism as fallback; reference case FND-003) = ACCEPTED (DIRECTIONAL). 0007B (`job`, `result`, `run-job`, context transport, scheduling, request by name) = DEFERRED. `CONTRACT_VERSION`, envelopes, golden files and persisted formats untouched. No implementation.

## 2026-12-08: ADR 0008 split in three; 0008A and 0008B accepted as directions, 0008C deferred
0008A (query of staleness between producer and consumer, reusing the fingerprints the harnesses already use, read only) and 0008B (local non-destructive persistence as an additional file) = ACCEPTED (DIRECTIONAL). 0008C (central store, sole ownership) = DEFERRED. Reference scenario: the staleness case found in Project 01. Validation stays in the harness; `form-apply`, the questionnaire, inputs, language model and project structure stay. No implementation.

## 2026-12-08: ADR 0009 accepted as a direction; review of ADR 0004 to 0009 complete
ADR 0009 = ACCEPTED (DIRECTIONAL): additive, no cut-over day, state derived from observable behaviour, no legacy or hub-ready classification, no `run-job`, no `orchestration` mark; golden files may be regenerated for a legitimate engineering correction; rollout protocol; acceptance by a fictitious harness. Reviewed: 0004, 0005, 0006, 0007A, 0008A, 0008B, 0009. Deferred: 0007B, 0008C. Consolidated in `docs/specs/adr-review-consolidated.md`.

## 2026-12-14: US-021, the job of a project
The coordinator keeps the client's delivery folder of each language (`job`) and gives it to every harness on each call:
`layout`, `publish` (`run --job`), `issue` (`issue --job`). Harnesses without the feature are skipped (what they offer is
read from their own `--help`). Checked end to end with the real pv-harness on a fictitious project: tree, memos, Word
and PDF issued, nothing hidden left in the job. Found: the registry's projects folder differs from the owner's (CHG-037).

## 2026-12-14: the form asks the blocking facts (CHG-039)
When a project has `discovery/facts.json`, the multidisciplinary form opens with a Discovery section that asks the
blocking facts still missing (choices from the values the rules compare with); `form-apply` writes the answers as given
facts. Only readiness is left (FND-005). Tests: 125 OK.
- Multidisciplinary form: N/A answer for every question and group headings (CHG-040).
