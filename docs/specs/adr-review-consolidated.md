# Architecture reference after the review of ADR 0004 to 0009

Date: 2026-12-08. This document consolidates the decisions of the user on ADR 0004 to 0009. It replaces nothing: each ADR
holds its own text, and this page is the single reading of all of them together. It opens no new ADR, no code and no line of work.

## 1. Final status of each ADR

| ADR | Subject | Status |
|---|---|---|
| 0004 | The coordinator is the single gateway between harnesses | ACCEPTED (DIRECTIONAL) |
| 0005 | Disciplines communicate through published data names | ACCEPTED (DIRECTIONAL) |
| 0006 | A harness does not depend on the physical structure of the project | ACCEPTED (DIRECTIONAL) |
| 0007A | `capabilities`: introspection of a harness | ACCEPTED (DIRECTIONAL) |
| 0007B | `job`, `result`, `run-job`, request by data name | DEFERRED |
| 0008A | Query of staleness between producer and consumer | ACCEPTED (DIRECTIONAL) |
| 0008B | Non-destructive persistence, local to each harness | ACCEPTED (DIRECTIONAL) |
| 0008C | Central store of inputs, answers and results | DEFERRED |
| 0009 | Additive transition, nothing removed | ACCEPTED (DIRECTIONAL) |

"Accepted (directional)" means: accepted as an architectural direction. It authorises no implementation, no migration, no
change of layout, of persistence or of existing projects, and it opens no work automatically.

## 2. Changes applied during the review

**0004.** Kept: the coordinator is the only gateway between harnesses; a harness does not know another harness nor the inside of
the coordinator. Removed as current fact: sole reader, sole writer and sole owner of the project (they are potential objectives of
0006 and 0008). Removed: versioning, planning, staleness and central storage (they belong to the ADR that implements them).
Added: observable criterion (detect a consumed result that is out of date), and the list of what acceptance does not imply.

**0005.** Kept: communication by data names, not discipline names; `consumes` and `produces` state a dependency of data. The
catalog stores only name, valid aliases, producers and consumers (no unit, meaning, rule or domain knowledge). Added:
`consumes` and `produces` are derived from existing artefacts, no duplicated lists; existing names are never renamed (aliases);
neutral examples (the `pv.` example was removed); consumer-named profiles such as `cad-bim` stay valid; `from_discipline` is
kept and complemented. Minimum implementation accepted in shape: variant B (`consumes`, `produces`, consistency check), with no
global graph, no automatic plan, no automatic resolution and no scheduler. Observable criterion: before running a harness the
coordinator detects data consumed without producer, data produced without consumer and ambiguous dependencies.

**0006.** Kept: a harness does not depend on the structure of another harness, nor on relative paths between disciplines, and it
can receive explicit context from outside. Removed as commitments: the coordinator writing `project.json`, sole ownership of the
inputs, hidden folders as a private cache. Kept in force: the decision on `.pvharness` and `.modeler3d`, the current layout,
compatibility with existing projects and the existing commands. Left to later decisions: the representation of the inputs and the
publication of artefacts. Preferred ways: additive explicit parameters (B) and new harnesses born with the new model (D); the
whole model for every harness at once (C) is not approved.

**0007.** Split in two. 0007A accepted: `capabilities` with the contract version, `consumes` and `produces`; it is not an
envelope, it has its own schema and independent version; the coordinator asks the harness and does not read internal files; the
current mechanism stays as a fallback. 0007B deferred: `job`, `result`, input hash, `run-job`, transport of context, scheduling and
request by data name. `CONTRACT_VERSION`, envelopes 1.0 and 1.1, golden files and persisted formats are not modified.

**0008.** Split in three. 0008A accepted: the coordinator queries, before a consumer runs, whether its last result is still valid
with respect to what it imports, reusing the information the harnesses already use to decide whether to regenerate. 0008B
accepted: each harness keeps the previous version of an input as an additional file before overwriting it, with no migration and no
change of existing formats. 0008C deferred. Kept: validation stays in the harness, `form-apply`, the questionnaire, the current
inputs, the language model and the structure of projects.

**0009.** Kept: additive, no cut-over day, backward compatibility, progressive rollout, fallback and coexistence of versions.
Removed: the `legacy` and `hub-ready` classification, the dependence on `run-job` and the `orchestration: "hub"` mark. The state of
a harness is derived from observable behaviour. Golden files may be regenerated for a legitimate engineering correction, never
only to fit the migration. G2 is never declared green without being executed. Main acceptance criterion: a fictitious harness.

## 3. Real problems each ADR solves

| ADR | Problem observed today (evidence) |
|---|---|
| 0004 | After PV was run again and `sync` reported "changed 25 outputs", `ask` kept reading the old build of the 3D modeller (Project 01): the coordinator has no notion of a stale consumer. |
| 0005 | A harness's needs are known only after it ran (`structure.posts` was found by `ask` after the modeller ran). What a harness "can give" is a hand-kept list of names (29 of 149 for PV). Two lists (modeller needs, PV profile) agree only by hand; there is no check across repositories. A name is published by two harnesses (`design.conditions`). |
| 0006 | The modeller records in `project.json` a relative path `../exchange/pv-harness-to-modeler3d-harness/...`, which assumes the sibling folder and its name. The coordinator cannot create the project of a discipline: the 3D project of Project 01 had to be created by hand. A harness leaves side files in the folder of the user (`model.sc.bak`). |
| 0007A | FND-003: the coordinator reads profiles as text and ignores `optional` and `may_omit`, so it answers `unpublished` for `structure.posts` although PV publishes it when declared. The contract version is taken with a regular expression from source code. |
| 0008A | The staleness case of Project 01 (reference scenario). |
| 0008B | H-11 and H-12: inputs are overwritten in place and only the previous value is logged; a plain `run` keeps no earlier version. |
| 0009 | Every additive change must be applied to 16 repositories (14 identical copies plus two variants); without a rollout protocol a mixed state is uncontrolled. Defines how the result is judged where G2 cannot be executed. |

## 4. Problems the review does NOT solve

- A central store of inputs, answers and results; a single ownership of the data (0008C).
- Transport of context to a harness by file, execution by job, `result` with input hash and scheduling (0007B).
- The representation of the inputs and the publication of artefacts (memos, figures, models, simulations, deliverables): no ADR
  decides them yet.
- Rows of the matrix that need a change of persisted format or location: group B (H-03, H-16, H-13, H-07, H-09, H-18, H-14
  writes, H-17), group C (H-11 and H-12 overwrite in place, H-10, Q-01, Q-02, Q-03, Q-05, Q-07, Q-08) and H-01 as a whole.
- Producer-consumer links by discipline (L-01 to L-04, L-06): the data names are accepted, but links, mailboxes and imports stay.
- Renaming of existing names (L-07, L-08): forbidden; only aliases are allowed.
- H-05 and H-19: open by decision of the user.
- The verification of the golden files of pv (G2) without the private reference project.
- No row changes state because of these acceptances. The official figures of `current-architectural-state.md` stay: 31.5 % by
  rows, 36.4 % weighted, 4 of 9 critical rows closed. L-09 (`structure.posts`) is a candidate for reclassification because PV
  now publishes it when declared (CHG-101); it has not been reclassified.

## 5. Dependencies between the ADR

- 0004 is the principle; no technical work needs it as a prerequisite.
- 0005 (`consumes`, `produces`) is carried by 0007A (`capabilities`); both derive their lists from manifests and profiles that
  already exist.
- 0007A has no prerequisite among the accepted ADR. It feeds the consistency check of 0005 and the reference case FND-003.
- 0008A uses the fingerprints the harnesses already have and the `links` that already exist; it gains from 0007A (names) but does not
  need it. 0008B is local and independent.
- 0006 states principles; its preferred ways (explicit parameters, new harnesses with the new model) follow the pattern
  `export --out` and the simulations folder variable that already exist.
- 0009 governs how every other accepted ADR would be rolled out.
- Deferred: 0007B depends on the representation of inputs and the publication of artefacts (still undecided); 0008C depends on
  0007B and on a decision about the ownership of the data.

## 6. Implementation authorised today

**None.** Every accepted ADR is a direction and none authorises code. The shapes accepted for a future implementation, each one to be
authorised explicitly, are:
- `capabilities` of a harness with the contract version, `consumes` and `produces` derived from existing declarations (0007A),
  with the current mechanism as a fallback;
- the consistency check of `consumes` and `produces` (0005, variant B);
- a read-only query of staleness of a consumer (0008A);
- a local additional file with the previous version of an overwritten input (0008B);
- the acceptance test of a fictitious harness (0009).

## 7. Explicitly out of scope

Catalog beyond names, aliases, producers and consumers; global graph; automatic planning, resolution and scheduler; `run-job`,
`job`, `result`; contract 1.2 and any change of `CONTRACT_VERSION`; envelopes 1.0 and 1.1; request by data name; central store;
sole ownership of data; the coordinator writing `project.json`; hidden folders as a private cache; any move, migration or removal
of folders, hidden folders or persistence; any change of project layout, of language model or of the questionnaire; any
modification of existing or real projects; retiring any existing command; regenerating golden files to fit the migration; new ADR.

## 8. Invariants that stay in force

`.pvharness` and `.modeler3d`, the layout `00-projects/<id>/<language>/<discipline>`, the existing commands, the existing suites,
the golden files, `CONTRACT_VERSION`, G2 reported as not verifiable, no real project touched, no commit and no push.
