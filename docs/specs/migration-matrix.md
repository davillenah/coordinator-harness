# Migration matrix

Status: preparation only, 2026-12-08. Built from `current-state-inventory.md`. No solutions, no code, no changes.

Rule for every row: the old path keeps working until its replacement is proven (ADR 0009). A row is closed only when existing tests and golden files pass unchanged.

## Legend
- **Priority**: 1 harness owns the project, or the coordinator enters a harness; 2 questions, forms and exchanges name paths, modules or disciplines; 3 profiles, links and exchanges encode producer-consumer relations.
- **Type**: `OWN-R`/`OWN-W` harness reads or writes the project; `INV-R`/`INV-W` coordinator reads or writes inside a harness; `PATH` physical path; `MOD` module; `DISC` discipline; `REL` explicit relation; `NAME` producer embedded in a name.
- **Severity**: Critical = mutates or owns project data, or is the explicit producer-consumer link itself; High = blocks substitution of a transformer or reaches internal layout; Medium = reachable only through a Critical or High row; Low = private cache or wording.
- **Order**: recommended sequence (1 first). Rule: smallest blast radius and fewest dependencies first; destructive writes before reads; entry points last; names last, after the catalog.
- **Repos**: how many repositories carry the same code (16 harness repositories share one skeleton; modeler3d has no questionnaire).

| ID | P | Location | Type | Severity | Impact | Repos | Depends on | Order |
|---|---|---|---|---|---|---|---|---|
| I-01 | 1 | coordinator `projects.py:119-125` (`add_import`) | INV-W | Critical | writes `imports` into the harness's own `project.json` | 1 (writes into 16) | - | 1 |
| I-02 | 1 | coordinator `forms.py:131` | INV-W | Critical | writes `answers.json` inside the harness's hidden questionnaire folder | 1 (writes into 15) | - | 2 |
| I-07 | 1 | coordinator `shared.py:38-86` | INV-W | High | creates links, moves and copies harness hidden folders | 1 | - | 3 |
| I-05 | 1 | coordinator `questions.py:68` | INV-R | High | reads `<hidden>/exchange.json` of each harness | 1 | - | 4 |
| I-06 | 1 | coordinator `projects.py` (`find_config`) | INV-R | High | reads each harness's `project.json` in its hidden folder or in view | 1 | - | 5 |
| I-04 | 1 | coordinator `forms.py:47,62-63` | INV-R | High | reads each harness's `questions.json` and `answers.json` by internal path | 1 | - | 6 |
| I-03 | 1 | coordinator `forms.py:127,133` | INV-W | High | drives the harness's `questionnaire apply` after editing its folder | 1 | I-02 | 7 |
| I-10 | 1 | coordinator `router.py:19,32-36` | INV-R | Medium | runs `handoff` inside the harness directory and expects its file at an internal path | 1 | I-09 | 8 |
| I-09 | 1 | `harnesses.json` keys `questionnaire_dir`, `handoff_dir`, `contract_file`, `profiles_dir`, `folder` | INV (layout knowledge) | High | coordinator knows each harness's internal layout | 1 | - | 9 |
| I-08 | 1 | coordinator `registry.py:37,50` | INV-R | Medium | reads harness source files as text (`envelope.py`, `handoffs/*.json`) | 1 | - | 10 |
| H-11 | 1 | `core/feedback.py:54,70-79` | OWN-W destructive | Critical | overwrites `inputs/<module>.json` in place; only the previous value is logged | 16 | - | 11 |
| H-12 | 1 | `core/questionnaire.py:108,164-179` | OWN-W destructive | Critical | overwrites input files with answers; writes `questions.json`, `applied.json` | 15 | I-02 | 12 |
| H-10 | 1 | `core/publishing.py:33-75` | OWN-W destructive | High | writes delivery folders in view and deletes files of an old manifest | 16 | - | 13 |
| H-09 | 1 | `core/pipeline.py:171,236-238,251,275-277,313,318` | OWN-W destructive | High | deletes and rewrites `build/<module>/`, `status.json`, `exchange.json` each run; one version kept | 16 | - | 14 |
| H-17 | 1 | modeler3d `core/exporting.py:25-134` | OWN-R/W | High | reads `exchange.json`; writes `exports/`, per-part scripts, component index | 1 | - | 15 |
| H-14 | 1 | `core/simulation.py:101-119,265,297-387` | OWN-R/W | High | reads inputs and project file; writes `sim-NNN`, moves to `archive-old-layout`, `rmtree` | 16 | H-04 | 16 |
| H-08 | 1 | `core/handover.py:32,35` | OWN-R/W | High | reads `build/exchange.json`, writes `build/handoff/<consumer>.json` | 16 | - | 17 |
| H-16 | 1 | `core/migration.py:17-35` | OWN-W | Medium | moves project file, inputs and questionnaire into the hidden folder; deletes old forms | 2 | H-03 | 18 |
| H-13 | 1 | `core/council.py:102,170` | OWN-R/W | Medium | reads and writes proposals and decisions files in the project | 16 | - | 19 |
| H-06 | 1 | `core/pipeline.py:201` | OWN-R + REL | High | reads every envelope listed in `imports`, paths into `../exchange/` | 16 | I-01 | 20 |
| H-04 | 1 | `core/pipeline.py:181,258,292` | OWN-R | Critical | reads `inputs/<module>.json`, `inputs/provenance/`, `inputs/i18n/<lang>/` by path | 16 | - | 21 |
| H-05 | 1 | `core/pipeline.py:299-305` | OWN-R | Medium | reads and copies `assets/<module>/` and `assets/i18n/` | 16 | - | 22 |
| H-07 | 1 | `core/pipeline.py:175,228,231` | OWN-R (private cache) | Low | reads its earlier `build/` as cache inside the project | 16 | H-09 | 23 |
| H-18 | 1 | `core/services.py:66-68` (16), `core/derived_cache.py:33-38` (pv) | OWN-W (cache) | Low | web-response cache and derived cache live in the project | 16 / 1 | - | 24 |
| H-19 | 1 | `cli.py:267,278,284` | OWN-R | Medium | `status`, `schemas`, `validate` read project files by path | 16 | H-01 | 25 |
| H-02 | 1 | `core/project.py:49` and `home()` | OWN-R | Critical | the harness decides where the project file lives and reads it | 16 | H-04 | 26 |
| H-03 | 1 | `core/hidden.py` (`.pvharness`, `.modeler3d`, one per harness) | OWN-W | High | creates and hides its own folder inside the project | 16 | H-02 | 27 |
| H-15 | 1 | `core/scaffold.py:58-89` | OWN-W | High | creates `project.json`, inputs, translations, `pending-data.md` | 16 | H-02 | 28 |
| H-01 | 1 | every harness `cli.py`: each command takes the project directory (`run`, `simulate`, `handoff`, `status`, `schemas`, `questionnaire`, `council`, `export`) | OWN (entry point) | Critical | the harness is handed the whole project; root of every H row | 16 | H-02, H-04 | 29 |
| Q-06 | 2 | `requests.from_discipline` in `contracts/envelope.py` (16 harnesses + coordinator `envelope.py`), `questions.py` routing | DISC | High | an exchange request names the discipline that should answer | 17 | - | 30 |
| Q-01 | 2 | `questionnaire.py:164`, question field `path` (`<module>.<json path>`) | PATH + MOD | High | a question names the physical input file and module it fills | 15 | H-12 | 31 |
| Q-03 | 2 | coordinator `forms.py:47-48,72` | DISC | Medium | form sections organised by discipline and harness folder | 1 | I-04 | 32 |
| Q-04 | 2 | `questionnaire_dir` in `harnesses.json` (set for pv only) | MOD (registry) | Medium | which harness has a form is registry data; modeler3d and 14 modules have none | 1 | I-09 | 33 |
| Q-07 | 2 | coordinator `forms.py` language sync, per-language folder copies | PATH | Medium | answers mirrored between physical language folders | 1 | I-02 | 34 |
| Q-05 | 2 | `scaffold.py:68`, `pending-data.md` | PATH | Low | second list of missing data, written as input paths | 16 | H-15 | 35 |
| Q-02 | 2 | question fields `expert`, `system` | MOD (role) | Low | question tied to an expert role and system type of a harness | 15 | - | 36 |
| Q-08 | 2 | manifest `delivery` (25 + 3 + 23 modules) | PATH + MOD | Low | delivery folder and document names fixed per module and language | 16 | H-10 | 37 |
| L-03 | 3 | coordinator `router.py:40-`, project `exchange/<source>-to-<target>/` (10 + 4 folders in samples) | REL (explicit) | High | folder and mailbox names encode both harnesses | 1 | L-02 | 38 |
| L-04 | 3 | `imports` in each discipline `project.json` | REL + PATH | High | lists a path into `../exchange/<a>-to-<b>/` | 16 | H-06, I-01 | 39 |
| L-05 | 3 | profiles `handoffs/*.json` (4 files) and `handover.py:35` | REL (consumer-named) | High | profile and handoff file are named after the consumer | 16 | H-08 | 40 |
| L-02 | 3 | coordinator `sync.py:19-46` (`deliver_link`) | REL (explicit) | Critical | resolves two disciplines, runs the source, adds an import to the target | 1 | I-01 | 41 |
| L-01 | 3 | root `project.json` `links[{from,to,profile}]` (`projects.py:92-125`) | REL (explicit) | Critical | declares producer to consumer by discipline name | 1 | L-02 | 42 |
| L-06 | 3 | `registry.py` `discipline`, `by_discipline` | DISC | Medium | discipline is the identity used by links, questions and forms | 1 | L-01 | 43 |
| L-07 | 3 | names `support.*` (4), `model.*` (8); pv needs `support.*`; modeler3d needs `array.*`, `layout.*`, `pv_module.datasheet`, `site.mount_height` | NAME + REL | High | the name encodes who consumes or produces it | 2 | L-05 | 44 |
| L-09 | 3 | `structure.posts` required by modeler3d, published by nobody | REL (unpublished) | Medium | a hidden dependency on a name no harness publishes | 1 | - | 45 |
| L-08 | 3 | 79 of 181 names with technology, method, tool or stage first segment; `design.conditions` in pv and lv | NAME | Medium | names describe the producer; gated by the catalog (not before it) | 3 | L-07 | 46 |

## Totals

| Priority | Critical | High | Medium | Low | Total |
|---|---|---|---|---|---|
| 1 (I rows: coordinator inside harnesses; H rows: harness owns project) | 7 | 14 | 6 | 2 | 29 |
| 2 (Q rows) | 0 | 2 | 3 | 3 | 8 |
| 3 (L rows) | 2 | 4 | 3 | 0 | 9 |

Findings: 46 (I 10, H 19, Q 8, L 9).

## Status log
The rows above are the baseline and are not edited. Status changes are listed here; the full state is in `current-architectural-state.md`.
- 2026-12-08: **H-02 reclassified as closed**, by decision of the user. The audit shows no layout decision outside `Project` in the 16 harnesses. H-05 and H-19 stay open.
