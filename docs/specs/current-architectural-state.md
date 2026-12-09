# Current architectural state (Estado Arquitectónico Actual)

Status: snapshot, 2026-12-08, after phases 1 and 2, H-04, the partial closing of H-02 (the accepted baseline) and iteration 1 (single writer of project data). The ownership priority was concluded by decision of the user on 2026-12-08 (section 7). H-02 was reclassified as closed on the same day (section 9).
Phases 1 and 2 and H-04 are accepted and frozen. The accepted baseline is the H-02 column below; iteration 1 is compared against it.
This document proposes nothing and plans nothing.
Source: the row-by-row comparison against `migration-matrix.md` (46 rows), measured on synthetic copies, never on a real project.
Evidence that could not be run is said so: the golden files of pv-harness need a private reference project that is not available here, so
G2 is **not verifiable**; it is not reported as green anywhere.

## Conclusion
Phases 1 and 2 fixed the problem of the **coordinator**: it no longer enters the harnesses and no longer depends on their internal layout.
H-04 made the **reads** of project data inside each harness go through one place, `Project`. The project still does **not** have a single
owner: the whole project handed to every command (H-01), the hidden folder (H-03) and every write are still decided inside each harness.
Where the project lives is decided only in `Project` in the 16 harnesses (H-02, closed). None of this is a data-first migration. The functional architecture is the same as before.

## 1. What is resolved
- The coordinator writes nothing inside a harness folder (I-01, I-02, I-03, I-07) and names no internal file or folder of a harness (I-04, I-05, I-06, I-10).
- Which harness has a questionnaire is no longer registry data (Q-04); form and answer syncing no longer read or write harness paths (Q-03, Q-07 partly).
- The registry lost `handoff_dir` and `questionnaire_dir` (I-09 partly).
- **H-04 (closed):** no module outside `Project` builds a path to read `project.json`, `inputs`, provenance, translations or assets, in all 16 harnesses.
  Before: 7 lines per repository did. After: 0. A test in each repository fails if a new one appears.
  Same layout, same files, same output: 235 commands compared on synthetic projects, same output and same files read in all of them.
- **H-02 (closed, section 9):** in the 16 harnesses no decision about the layout of the project is taken outside `Project`
  (`has_visible_document`, `new_home`, `translation_file`, `pending_file`, `questionnaire_directory`; CHG-183 and CHG-051, accepted).
  `hidden.py`, `INTERNAL` and `ensure_internal` stay out of scope and belong to H-03. `migration` keeps only the transition logic that was authorised
  (it moves files between the two layouts and delegates the detection to `Project`). Compatibility with the layout in view and with the hidden
  layout is still verified, and no observable behaviour changed. 101 commands compared on synthetic projects in both layouts: same output, same files read,
  same files written (the `fingerprint.json` files differ by design).
- Result (baseline): 10 of the 46 original rows closed and 5 partly closed (I-09, Q-03, Q-07, H-14 and H-02). After the reclassification of section 9: 11 closed and 7 partly closed.

- **Iteration 1 (after the baseline):** the layout audit finds no layout decision outside `Project` in the 14 modules either (H-02 was reclassified as closed, section 9), and the data of a project is written only through `Project` in all 16
  harnesses (`write_document`, `write_inputs`, `write_translation`, `write_pending`, `record_decision`, `write_questionnaire*`). The design loop,
  the questionnaire and scaffold write nothing by themselves. See section 6.

## 2. What remains open
- **I-08**: the coordinator still reads each harness's contract file and handoff profiles as text. Left open by decision.
- **I-09** (partly): `contract_file`, `profiles_dir` and `folder` are still registry data.
- **H-01 (open):** every command of every harness still takes the whole project directory (10 or 11 commands per harness, two more than before phase 2).
- **H-11, H-12, H-15 (partly closed, iteration 1):** the writes go through `Project`, but an input file is still overwritten in place (H-11, H-12) and a new
  project is still laid out by the same steps (H-15). Only the place of the write changed, not what is written.
- **H-02:** closed (section 9); it is no longer open.
- **H-03, H-05 to H-19** (17 rows): open. H-14 is partly closed: its reads of the inputs and the project file go through `Project`; its writes, moves and deletions do not.
- **Q-01, Q-02, Q-05, Q-06, Q-08** open; **Q-03 and Q-07** partly closed.
- **L-01 to L-09** (all 9): links, exchange folders, imports, profiles named after the consumer, discipline as identity and producer-bearing data names are untouched. Out of scope.
- CHG-015 (line endings of `answers.json`) is not pursued now.

## 3. Share of the total risk removed
Same criterion as the original matrix (its 46 rows and their severities).

| View | After phases 1 and 2 | After H-04 | Baseline (H-02 partly) | After iteration 1 | **Official now (H-02 closed)** |
|---|---|---|---|---|---|
| Rows (closed 1, partly closed 0.5) | 22.8 % (10.5 of 46) | 26.1 % (12 of 46) | **27.2 %** (12.5 of 46) | 30.4 % (14 of 46) | **31.5 %** (14.5 of 46) |
| Critical rows closed | 2 of 9 | 3 of 9 (I-01, I-02, H-04) | 3 of 9 (H-02 is partly closed) | 3 of 9 | **4 of 9** (I-01, I-02, H-02, H-04) |
| Weighted by severity 4, 3, 2, 1 (a convention of the analysis, not of the matrix) | 24.4 % | 28.8 % | 30.4 % | 34.8 % | **36.4 %** |
| I-* rows (the coordinator's side) | 85 % | 85 % | 85 % | 85 % | 85 % |
| H-* rows (project ownership in the harnesses) | 0 % | 7.9 % (1.5 of 19) | **10.5 %** (2 of 19) | 18.4 % (3.5 of 19) | **21.1 %** (4 of 19) |
| Q-* rows | 25 % | 25 % | 25 % | 25 % | 25 % |
| L-* rows (links, exchange, imports, profiles, relations between disciplines) | 0 % | 0 % | 0 % | 0 % | 0 % |

After the baseline roughly three quarters of the original risk remained (72.8 % by rows); after iteration 1, 69.6 %; after the H-02 reclassification, 68.5 %.

## 4. Objectives not reached yet
- A single owner of the project: not reached (H-01 and H-03 open, H-02 closed, the writes of H-11, H-12 and H-15 only partly closed).
- Harnesses as black boxes that know nothing of project folders: not reached.
- A coordinator with no knowledge of a harness's files: not reached, because I-08 is open.
- Independence between disciplines: not reached. Producer and consumer are still named in links, profiles, exchange folders and imports (L-*).
- Data-first operation (catalog, consumes and produces, transformers, provenance): not started. ADRs 0004 to 0009 are still proposed.
- Fewer dependencies on forms, profiles and exchange: only the path knowledge fell; the dependence on those concepts did not.

## 5. Statements we must not make yet
- "The project has a single owner."
- "The architecture is data-first" or "the hub-and-spoke migration is done".
- "The harnesses are black boxes", or "the coordinator is independent of the harnesses". It depends on three commands in all 16 harnesses
  (`import`, `show`, `questionnaire apply --answers`).
- "The project has a single owner": the layout decision and the writes of project data are in `Project` in each harness, but each harness still owns its project.
- "Writes of project data are safe or versioned": an input file is still overwritten in place.
- "H-03 was opened or reduced": `hidden.py`, `INTERNAL` and `ensure_internal` are untouched.
- "Links, exchange, imports or profiles are decoupled."
- "Disciplines no longer depend on each other."
- "Most of the risk is gone." About a quarter is.
- "The golden files pass", or that G2 is green. G2 is **not verifiable in this environment**: the golden tests are skipped.
  The main evidence of equivalence is G1 executed, G3 executed, path audits and comparison of hashes.
- "A real project was migrated or validated." No real project was used; everything was checked on synthetic copies and fixtures.
- "ADRs 0004 to 0009 are implemented." They are proposed.

## 6. Iterations since the baseline
Each iteration is measured on synthetic projects only. Evidence is split into executed, skipped and not verifiable.

### Iteration 1: single writer of project data
Scope: H-02 (the 14 modules), H-11, H-12, H-15. Not touched: `hidden.py`, `INTERNAL`, `ensure_internal` (H-03), build, cache, published, council,
simulation, export, library, the contract, the coordinator, the registry and the 14 module layouts (project file in view).

| Row | Severity | Baseline | After | Why |
|---|---|---|---|---|
| H-02 | Critical | partly | closed (reclassified, section 9) | audit: no layout decision outside `Project` in 16 of 16 harnesses (one variant per family, 0 sites) |
| H-11 | Critical | open | partly | the design loop writes inputs and decisions through `Project`; the overwrite in place is unchanged |
| H-12 | Critical | open | partly | the questionnaire writes through `Project`; same overwrite of inputs, same `questions.json` and `applied.json` |
| H-15 | High | open | partly | scaffold writes nothing itself; the creation steps are the same |

Executed: G1 on all 16 repositories: 16 of 16 pass (pv-harness 846 tests with 146 skipped; modeler3d-harness 282; each of the 14 modules 110, lv 432,
with 1 to 3 skipped). G3 (before and after, synthetic projects): 297 commands in the 16 harnesses plus 17 in lv with a questionnaire round, same
output, same files read, same files written (`fingerprint.json` aside, which changes by design); the design ledger run on a synthetic project in both
layouts: same files and hashes in pv, modeler3d, mv and lv. Path and write audits: `test_project_writes_audit.py` in every repository.
Skipped: the 146 skipped tests of pv-harness, which need the private reference project (the feedback integration tests among them).
Not verifiable here: G2 (pv golden files).

Regression found and fixed: the test double `FakeProject` of lv-module wrote inputs to a place `Project` no longer uses and failed one test; the
double now asks `Project.inputs_file`. No product behaviour changed.

New risks: (1) the feedback integration tests of pv-harness are skipped, so the feedback write is checked only by the new writer tests, the lv unit
test and the ledger probe; (2) `Project` grows (about 9 methods), which is the intended single point but also the next place to split.
Sensitivity (figures of the iteration, H-02 then partly closed): if H-11, H-12 and H-15 were counted as open, the result is 27.2 % by rows (12.5 of 46) instead of 30.4 %. With H-02 closed (section 9) the same sensitivity gives 28.3 % instead of 31.5 %.

## 7. Conclusion of the ownership priority (decision of the user, 2026-12-08)
The ownership work that can be done without changing observable behaviour, public contracts or the effective layout is finished. Not authorised:
changes of observable behaviour, changes of public contracts, migration of projects, relocation of data, removal of the hidden folder.

| Row | Official status | Reason |
|---|---|---|
| H-04 | closed | every read of project data goes through `Project`, in 16 of 16 harnesses |
| H-02 | partly closed at matrix level (superseded by section 9: closed) | closed in pv-harness and modeler3d-harness at the time of the decision; the audit of iteration 1 finds no layout decision outside `Project` in the 14 modules either |
| H-11, H-12, H-15 | partly closed | one write path exists (`Project`); the overwrite in place did not change |
| H-01, H-03, H-16 | open | closing them needs a change of public contract or of observable behaviour |

Rows of the I and Q families and of the other H rows are unchanged by this conclusion. Next block: Q-* (re-evaluation only; nothing implemented).

## 8. Q-* frozen and global re-evaluation (2026-12-08)
**Q-* is frozen** by decision of the user. There is no significant reduction possible inside the current restrictions. Any real closing of Q-*
needs a change of format, of public contract, of persisted data or of observable behaviour. L-* and Data-First are not continued either.
(One finding of the re-evaluation: Q-02 speaks of a question field `system` that does not exist in the code; only `expert` does.)

Restrictions applied to every row: no change of public contracts, no change of observable behaviour, no migration of real projects, no change of persisted data.
The rows not closed were 36: 16 frozen (Q-01, Q-02, Q-03, Q-05, Q-06, Q-07, Q-08 and L-01 to L-09) and 20 below. With H-02 closed (section 9) they are 35, and the H-02 row of the table no longer counts.

| Row | Sev. | Status | Blocked by | Benefit if worked | Cost |
|---|---|---|---|---|---|
| I-08 | Medium | open | a new command or contract to give the profiles and the contract text (left open by decision) | none inside the restrictions | blocked |
| I-09 | High | partly | the same (`contract_file`, `profiles_dir`) | none | blocked |
| H-01 | Critical | open | public CLI contract: each command takes the whole project | none | blocked |
| H-02 | Critical | closed (section 9) | nothing: reclassified after this table was written | none | none |
| H-03 | High | open | observable behaviour: the harness creates and hides its folder | none | blocked |
| H-16 | Medium | open | depends on H-03 | none | blocked |
| H-05 | Medium | open | **not blocked:** the reads of assets go through `Project` (the H-04 criterion names assets); the copy into `build` is H-09 | 0.5 row if counted partial (evidence, no work) | none; the audit exists |
| H-19 | Medium | open | **not blocked:** `status`, `schemas` and `validate` read through `Project`; the command still takes the whole directory (H-01) | 0.5 row if counted partial (evidence, no work) | none; the audit exists |
| H-06 | High | open | needs the coordinator to hand the envelopes over: a contract change | none | blocked |
| H-07 | Low | open | depends on H-09 | none | blocked |
| H-08 | High | open | the handoff file is named after the consumer: observable and a contract | none | blocked |
| H-09 | High | open | rewrites `build` each run: versioning would change behaviour | none | blocked |
| H-10 | High | open | deletes and rewrites delivery folders: persisted data and behaviour | none | blocked |
| H-11, H-12 | Critical | partly | the overwrite of an input in place: behaviour | none beyond the write path done | blocked |
| H-13 | Medium | open | the council record lives in the hidden folder: location (H-03) | none | blocked |
| H-14 | High | partly | writes of the simulation folders: behaviour and location | none beyond the reads done | blocked |
| H-15 | High | partly | the creation steps of a new project are the same: behaviour | none beyond the write path done | blocked |
| H-17 | High | open | exports of modeler3d: behaviour and location | none | blocked |
| H-18 | Low | open | location of the caches | none | blocked |

**Not blocked, with a benefit in the matrix:** H-05 and H-19 only, and only as a reclassification by evidence. Counting both as partly closed would move the
total from 30.4 % to 32.6 % by rows (34.8 % to 36.4 % weighted) at the time of the table (H-02 then partly closed). It was **not applied**: the user decided that H-05 and H-19 stay open (section 9).
Everything else is blocked.

### Iteration 2: verification of what the ownership work changed (real risk, no matrix movement)
The matrix has no row left that can be reduced inside the restrictions. The risk that does remain is verification, so the next objective was chosen on that:
line coverage (`sys.monitoring`, executed tests only) of the files the ownership work changed showed code that no executed test reached.

| Code | Executed lines before | After |
|---|---|---|
| `core/feedback.py` (design loop) | pv 45 %, modeler3d 45 %, module skeleton 36 % | 100 % in the three |
| `core/scaffold.py` (`create`, `from_project`) | module skeleton 23 %, modeler3d 82 % | 84 % to 87 % |
| the inputs and project-file snapshot of `simulate` | not executed in the 13 modules without examples | executed by a whole `simulate` on a project with no modules, in each layout |

Added in all 16 repositories, tests only, no source changed: `tests/unit/test_data_flows.py` and `tests/unit/test_simulation_snapshot.py`.
Mutation check on pv-harness, modeler3d-harness and mv-module: breaking `write_inputs`, `record_decision`, `write_pending` or the decisions file makes the tests fail (12 of 12
mutants caught), and so does breaking `copy_inputs` or `read_document` in `simulate` (6 of 6). In the first version of the tests one mutant survived (`write_inputs` always
writing module `m`) because they used a single module; they were strengthened to use two.

Regression found and corrected, in the evidence and not in the product: the first check that the H-02 characterization tests describe the behaviour before the
change ran against the new code, because each repository's `tests/__init__.py` puts its own `src` first on the path. It was repeated with the tests copied next to the
snapshot of the previous source, and passes there (pv-harness and modeler3d-harness).
Previous before and after comparisons were not affected: they run `harness.py` from the snapshot folder, which was confirmed by the differences they reported when a snapshot lacked a folder.

Not verifiable: G2. Skipped: the 146 skipped tests of pv-harness (they need the private reference project); the measurement of their coverage is therefore a lower bound.

## 9. Reclassification of H-02 (decision of the user, 2026-12-08)
- **H-02: closed.** Reason: the audit shows no layout decision outside `Project` in the 16 harnesses (one variant per family: pv-harness, modeler3d-harness and the module skeleton, 0 sites).
- **H-05 and H-19 stay open.** No other row changed. H-01, H-03, Q-* and L-* are not opened; nothing was implemented.

| Measure | Before (section 8) | After H-02 closed |
|---|---|---|
| Rows closed | 10 | 11 (I-01 to I-07, I-10, Q-04, H-04, H-02) |
| Rows partly closed | 8 (I-09, Q-03, Q-07, H-02, H-11, H-12, H-14, H-15) | 7 (I-09, Q-03, Q-07, H-11, H-12, H-14, H-15) |
| By rows (closed 1, partly 0.5) | 30.4 % (14 of 46) | **31.5 %** (14.5 of 46) |
| Weighted by severity 4, 3, 2, 1 | 34.8 % | **36.4 %** |
| Critical rows closed | 3 of 9 | **4 of 9** (I-01, I-02, H-02, H-04) |
| I-*, Q-*, L-* | 85 %, 25 %, 0 % | unchanged |
| H-* | 18.4 % (3.5 of 19) | **21.1 %** (4 of 19) |
| Risk that remains, by rows | 69.6 % | **68.5 %** |

Evidence is the one of iteration 1: G1 executed in the 16 repositories, G3 executed on synthetic projects, path and write audits. G2 is not verifiable here.

## 10. Rows blocked, why, and what would unblock them (autonomous execution, 2026-12-08)
Rule applied: a row that needs a change of public contract, of observable behaviour, of a public format or of persisted data is blocked. A row is reclassified only by
executed evidence; H-05 and H-19 stay open by decision of the user (section 9). Every compatible change found has been made (sections 6 and 8). Traced in coordinator `CHG-036`.

| Group | Rows | Why blocked | Change of product or architecture needed |
|---|---|---|---|
| A. Public contract | H-01, I-08, I-09 (rest), H-06, H-08, Q-06 | each command takes the whole project directory; the coordinator reads each harness's contract file and profiles as text; the harness reads the envelopes of other disciplines by path; the handoff file is named after the consumer; a request names the discipline that should answer | a harness interface that receives its context by file and returns a result (a job), a `capabilities` and profiles command, envelopes handed over by the coordinator, handoff and requests by data name. This is contract 1.2 (ADR 0007), not approved |
| B. Observable behaviour and location | H-03, H-16, H-13, H-07, H-09, H-18, H-14 (writes), H-17 | the harness creates and hides its folder inside the project, rewrites `build` each run, keeps caches, council records, simulations and exports there | a state folder given by the caller instead of one created inside the project; versioned builds; a decision on where council records and caches live. Changes what a project contains on disk |
| C. Persisted data and public formats | H-11, H-12 (overwrite in place), H-10, Q-01, Q-02, Q-03, Q-05, Q-07, Q-08 | an input file is overwritten in place; delivery folders are rewritten; `questions.json`, `answers.json`, `expert`, `path`, `pending-data.md`, per-language answers and delivery names already exist in real projects | versioned or non-destructive inputs; a migration of existing projects; new formats for questions and answers. Each needs a decision about real projects, which are not to be touched |
| D. Producer-consumer relations | L-01 to L-09 | links, exchange folders, imports, profiles named after the consumer, discipline as identity and producer-bearing names | the data catalog with consumes and produces, transformers and provenance (ADRs 0004 to 0009, proposed). Out of scope by decision |

Nothing is left that can be reduced without breaking one of the restrictions. Figures stay as in section 9: 31.5 % by rows, 36.4 % weighted, 4 of 9 critical rows closed.
