# Target architecture: Project → Coordinator → Harnesses

Status: proposed, for review and approval. Design phase only: no code, contract, test or golden file changes.
Update 2026-12-08: ADR 0004 to 0009 were reviewed one by one and accepted as directions with changes, or deferred; the
consolidated reading is `adr-review-consolidated.md`, which prevails over this document where they differ.
Decisions are in ADRs 0004 to 0009; work is in the three product backlogs (items `US-011`..`US-019` here,
`CHG-173`..`CHG-179` in pv-harness, `CHG-042`..`CHG-048` in modeler3d-harness).

## 1. The paradigm change
| Today | Target |
|---|---|
| Harness ↔ project: the harness is run on `<project>/<lang>/<discipline>` and reads and writes its own files there | Project → Coordinator → Harness: only the coordinator touches the project |
| Harness ↔ harness: `link {from, to, profile}`, `route SOURCE TARGET`, `requests.from_discipline`, profiles named after the consumer (`cad-bim`, `photovoltaic`) | No harness names another. Harnesses declare `consumes` and `produces` data names; the coordinator builds the graph |
| Project owner: each harness owns a hidden folder (`.pvharness`, `.modeler3d`) with `project.json`, inputs, questionnaire | One owner: the coordinator. A harness receives a job and returns a result |

Rule of thumb: the 101st harness is added by a registry entry and a capabilities declaration, and nothing else changes.

## 2. Roles
- **Project** (single source of truth): `project.json`, inputs, forms, documents, configuration, persisted results.
- **Coordinator** (no engineering logic): read and write the project, resolve dependencies, build the context of a job,
  plan runs, version results, detect staleness, call harnesses, store results.
- **Harness** (black box): input → processing → output. Knows nothing of project folders, project language, other
  harnesses or the coordinator's internals.

## 3. Data catalog and dependency graph
Each harness declares (in a `capabilities` document, ADR 0005):
```json
{"id": "pv-harness", "contract": "1.2", "consumes": ["site.latitude", "array.tilt"],
 "produces": ["pv.panel_count", "pv.capacity_kwp"], "jobs": ["simulate", "handoff"]}
```
The coordinator reads every declaration, builds a bipartite graph (data name ↔ harness), and derives from it: who can
answer a request, the run order, which results are stale when an input changes, and which names nobody produces (gaps) or
several produce (ambiguity, resolved by a project-level preference, never by a harness).
Names follow the existing rule: dotted lower_snake_case (`NAME` in `envelope.py`). A name is owned by its first
publisher in the catalog; the catalog entry (unit, meaning) is the contract, not the producer.

## 4. Impact analysis
| Area | Impact |
|---|---|
| Contract | Additive evolution 1.1 → 1.2: `capabilities`, `consumes`, `produces`, `job`, `result` (ADR 0007). Envelope 1.0/1.1 stays valid |
| Coordinator | New: catalog, graph, planner, job runner, result store, staleness. Existing commands unchanged and kept |
| pv-harness, modeler3d-harness | New: `capabilities` command, `run --job` entry that takes the context by file and writes a result; the current project-path commands stay |
| The 14 `291-*-module` harnesses | Same two additions each, done from the same template. Counted in the coordinator item `US-019` |
| Tests and golden files | Untouched. New tests are added beside them; goldens are never regenerated in this transition |
| Forms | The questionnaire stays in the harness (it knows what to ask); the coordinator stores the answers (ADR 0008) |
| Docs | `architecture.md`, `communication-contract.md` (each harness), registry docs gain a "target" section when each step lands |

## 5. Conflicts with current ADRs and rules
| Existing | Conflict | Resolution |
|---|---|---|
| ADR 0001 harnesses independent, coordinator talks by CLI and contract | None: the target strengthens it | Kept; ADR 0004 builds on it |
| ADR 0002 shared contract, not shared engine; coordinator has its own reader | None | Kept; the contract grows additively (ADR 0007) |
| ADR 0003 projects outside harnesses, `<id>/<language>/<discipline>` | Partial: it names the discipline folder inside the project, which a black box must not know | Layout stays as the coordinator's private detail; harnesses stop seeing it (ADR 0006). Amended, not replaced |
| Architecture, "Hidden folders": harness-owned `.pvharness`, `.modeler3d` with `project.json` and inputs | Direct: the harness owns project files | Transitional. The coordinator will write the job context and read the result; the hidden folder becomes the harness's private cache (ADR 0006) |
| `link`/`sync`/`route`: `from` and `to` discipline names | Direct: explicit discipline-to-discipline coupling | Kept working; marked legacy. The graph replaces them (ADR 0005, 0009) |
| `requests.from_discipline` (contract 1.1) | Names a producing discipline | Kept; a request by data name only is added (ADR 0007) |
| Handoff profiles named after the consumer (`cad-bim`, `photovoltaic`) | The producer knows who consumes | Profiles stay; `produces` is listed by name, independent of any consumer (ADR 0005) |
| CHG-003/CHG-004 (read as text until `capabilities`; state folder) | They announce this target | Absorbed by `US-012` and `US-017` |
| CHG-005 (one 3D model per project, root-level) | Compatible, and simpler once the coordinator owns the layout | Done inside `US-016` |

No existing ADR is rejected. ADR 0003 gets an "amended by 0006" line when 0006 is approved.

## 6. Minimal changes per repository
**coordinator-harness** (all additive): `catalog.py` (reads capabilities, falls back to the current text reading while a
harness lacks them), `graph.py` (dependency graph, gaps, ambiguity), `jobs.py` (build context, run the harness in a
subprocess, collect the result), `results.py` (versioned store, content hash, staleness), commands `catalog`, `graph`,
`plan`, `run-job`, `status`. Existing commands and tests unchanged.

**pv-harness**: `capabilities` command (closes CHG-103); `run-job <job.json>` that reads `consumes` values from the job
file instead of the project path, and writes `result.json` with the `produces` values; a declared `consumes` list built
from the inputs it really reads; golden files and current commands untouched.

**modeler3d-harness**: same two commands (closes CHG-014); the geometry it needs from PV (`pv.panel_count`, layout) is
declared as named data, never as "PV"; `3d_model` folder handling stays inside the harness until the coordinator owns it.

## 7. Transition strategy without a break
1. Design (this document, ADRs, backlogs): approval before anything else.
2. Add contract 1.2 as an optional layer; a harness that publishes `capabilities` is "hub-ready", others stay "legacy".
3. Coordinator reads both kinds (capabilities or the old text reading) and shows both in `list`.
4. Harnesses gain `capabilities` and `run-job` one at a time, each with its own tests; current commands remain.
5. Coordinator adds `graph` and `plan` on the declared data and compares with the current `links`; differences are reported.
6. A project is switched per project with a flag in its `project.json` (`orchestration: "hub"`); default stays `legacy`.
7. Only when every harness is hub-ready and a full project has run both ways with equal results, ask for approval to
   deprecate legacy commands. Nothing is deleted in this plan.

## 8. Technical risks
| Risk | Mitigation |
|---|---|
| Name collisions or drift between two producers of one name | Catalog owns names and units; `graph` reports ambiguity; project-level preference |
| A harness reads more than it declares in `consumes` | Job context contains only declared names; a missing one fails the job, not silently |
| Staleness too coarse or too fine | Hash per datum, not per file; rerun only dependants; test with the sample projects |
| Cycles in the graph (PV needs a 3D result which needs PV) | Detected by `graph`; reported with the cycle path; iteration is an explicit, bounded job option |
| Two sources of truth during transition | The project stays the only source; results are stored by the coordinator and copied nowhere else |
| Hidden-folder harnesses depend on file paths | Context passed as a file argument; harness writes in its own scratch folder given by the coordinator |
| Run cost of many harnesses | Plan runs only stale nodes; results cached by input hash |
| Contract 1.2 breaking old readers | Fields optional, unknown fields ignored, major version stays 1 |
| Privacy: project data in logs or the repos | `check_privacy.py` in every repository; results live in the project, never in a harness |
| Scale to 100 harnesses (registry, startup time) | Capabilities cached by contract hash; `check` runs in parallel |

## 9. Implementation order
1. ADRs 0004–0009 approved (this phase).
2. Contract 1.2 text in each harness's `communication-contract.md` (docs only, versioned).
3. `capabilities` in pv-harness and modeler3d-harness; coordinator `catalog` reads them (replaces CHG-003).
4. Coordinator `graph` and gap report beside the current `ask`.
5. `run-job` in pv-harness, then modeler3d-harness; coordinator `jobs` and `results`.
6. Coordinator `plan` and staleness; equivalence run on the sample projects (hub vs legacy).
7. Project-owned inputs and forms (ADR 0008), hidden folders become harness cache.
8. Template and the 14 module harnesses; the 15th and later require no change elsewhere (acceptance test: add a dummy
   harness with only a registry entry and a capabilities file).
9. Approval to deprecate legacy commands.
