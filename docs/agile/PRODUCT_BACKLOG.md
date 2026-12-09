# Product backlog

Single list of pending work. `US` is a user story, `CHG` a change left open by an earlier modification.
Priority: 1 highest. Status: open, in progress, blocked, done. No project data here.

## Epics
- E1 Registry, contract checks and routing between harnesses.
- E2 Projects, languages, forms and the shared folder.
- E3 Governance and structure of every harness.
- E5 Hub architecture: Project → Coordinator → Harnesses (ADRs 0004-0009, design approved first).

Changes that another harness must make are written in that harness's own backlog, not here.

## Items
| ID | Epic | Title | Impact | Affected | Priority | Status |
|---|---|---|---|---|---|---|
| US-001 | E1 | Registry, envelope check, `route` | harnesses exchange checked envelopes | `registry.py`, `envelope.py`, `router.py` | 1 | done |
| US-002 | E1 | Questions between harnesses (`questions`, `ask`) | gaps are visible | `questions.py` | 1 | done |
| US-003 | E2 | Projects outside the harnesses, languages, `link`, `sync` | disciplines interact on one project | `projects.py`, `sync.py` | 1 | done |
| US-004 | E2 | Forms per language, synchronised, `form-apply` | answers reach the input JSON | `forms.py` | 1 | done |
| US-005 | E2 | One shared hidden folder per project (`share`) | no duplication between languages | `shared.py` | 2 | done |
| US-006 | E3 | Structure standard and `structure` check for the domain harnesses | same skeleton everywhere | `structure.py`, `structure.json` | 2 | done |
| US-007 | E3 | The coordinator follows the common structure it checks in the others | all harnesses alike | whole repository | 2 | done |
| CHG-001 | E2 | The JavaScript of the forms is never executed by the tests (no `node` in the environment) | a script error is found by hand | `forms.py`, `tests` | 2 | open |
| CHG-002 | E2 | Forms synchronise when an answer is accepted, not live in the browser | a second form shows the answer after `form-apply` | `forms.py` | 3 | open |
| CHG-003 | E1 | Harnesses are read as text (profiles, contract version) until each offers a `capabilities` command (pv CHG-103, modeler3d CHG-014) | breaks if those files move | `registry.py` | 3 | open |
| CHG-004 | E2 | `share` depends on links until the harnesses accept a state folder (pv CHG-108, modeler3d CHG-019) | a copy of a project duplicates the content | `shared.py` | 3 | open |
| CHG-005 | E1 | One copy of the 3D model per project (modeler3d rule 32, CHG-033): the registry places the `3d_model` folder at the project root and not in every language folder; the form, `links` and `sync` find it there and pass the language to the harness (`--lang`). Today each language folder holds its own copy (29 MB twice) | the same model duplicated by language, able to differ | `registry.py`, `structure.py`, `forms.py`, `sync.py`, `docs/architecture.md` (hidden folders paragraph) | 1 | open: asked by the user for the 3D model; the 3D harness already works on `<project>/3d_model` |
| CHG-006 | E2 | Generate only the language the user chose: the harnesses now do it in `simulate` (pv CHG-153, modeler3d CHG-035). The coordinator still creates a full copy and a form for each declared language; it should keep the chosen language in the project metadata and write one form | double generation and duplicated folders | `projects.py`, `forms.py`, `registry.py` | 2 | open |
| CHG-007 | E1 | `projects` and `link` found no `photovoltaic` discipline when its `project.json` is in the hidden folder (`.pvharness`): `disciplines_of` looks for the file through `find_config`, in view or hidden | the real project listed only `3d-modeling` | `projects.py`, `tests/test_coordinator.py` | 1 | done |
| CHG-008 | E1 | `sync` passes `--allow-synthetic` to the source harness only when the root `project.json` says `kind: fictitious`; a real project still refuses invented data | blocked exchange in the ten invented sites | `projects.py`, `router.py`, `sync.py`, `tests/test_coordinator.py` | 1 | done |
| CHG-009 | E1 | The ten invented sites declare only the link photovoltaic to 3d-modeling (`cad-bim`); the reverse link (`photovoltaic` profile, support geometry) applies only to a closed support (modeler3d publishes it only for the leaning support). Decide whether `link` should refuse or warn when the source cannot publish the profile | a declared link that always fails in `sync` | `sync.py`, `projects.py` | 3 | open |
| CHG-010 | E4 | `new-project` creates `00_inputs` and no root `project.json` language list for projects laid out by hand; the ten sites were given the root file by a script. Offer `new-project --kind fictitious --languages es` that also creates each discipline folder through the harnesses | manual root file | `projects.py`, `cli.py` | 3 | open |
| US-011 | E5 | Approve ADRs 0004-0009 and the target architecture (design only; nothing below starts before) | one agreed target | `docs/adr`, `docs/specs` | 1 | open: awaiting user approval |
| US-012 | E5 | `catalog.py`: read each harness's `capabilities`, fall back to the current text reading for legacy harnesses; `list` shows legacy or hub-ready (absorbs CHG-003) | registry independent of harness file layout | `catalog.py`, `registry.py`, `tests` | 1 | open |
| US-013 | E5 | `graph.py` and `graph` command: bipartite graph of data names, run order, gaps, ambiguity, cycles | no explicit discipline-to-discipline links | `graph.py`, `cli.py`, `tests` | 1 | open |
| US-014 | E5 | `jobs.py` and `run-job`: build the context from consumed names, run the harness in a subprocess with a scratch folder, collect the result | harness is a black box | `jobs.py`, `cli.py`, `tests` | 1 | open |
| US-015 | E5 | `results.py`: versioned result store by input hash; staleness per datum; `status` and `plan` commands | rerun only what changed | `results.py`, `cli.py`, `tests` | 2 | open |
| US-016 | E5 | Coordinator-owned layout: project `orchestration` flag (`legacy` default, `hub`), `3d_model` at project root (absorbs CHG-005), language kept in metadata (absorbs CHG-006) | one owner of the project | `projects.py`, `registry.py`, `structure.py` | 2 | open |
| US-017 | E5 | Inputs, answers and forms stored by the coordinator and passed in the job; the hidden harness folder becomes a cache; state folder given to harnesses (absorbs CHG-004) | project files owned once | `forms.py`, `shared.py`, `jobs.py` | 2 | open |
| US-018 | E5 | Acceptance test: a dummy harness added only by registry entry and capabilities file is planned and run, and no other harness changes | harness number 101 costs nothing elsewhere | `tests` | 1 | open |
| US-019 | E5 | Template and rollout to the 14 `291-*-module` harnesses (`capabilities`, `run-job`) and to the structure standard (`structure.json`) | all harnesses alike | `structure.json`, each module backlog | 3 | open |
| CHG-011 | E5 | `link`, `sync`, `route` and `requests.from_discipline` name disciplines explicitly: mark legacy, keep working, compare with the graph while both exist (ADR 0005, 0009) | coupling by name until the graph replaces them | `sync.py`, `router.py`, `questions.py` | 3 | open |
| CHG-012 | E5 | `docs/architecture.md` still describes harness-owned hidden folders and discipline links; add a target section when US-012 lands and amend ADR 0003 after ADR 0006 is approved | docs out of date with the target | `docs/architecture.md`, `docs/adr/0003` | 3 | open |
| CHG-013 | E5 | The 14 `291-*-module` harnesses are in `harnesses.json` but are not yet compared by `structure` nor have profiles beyond `lv` | registered, not yet hub-ready | `harnesses.json`, `structure.json` | 3 | open |
| CHG-014 | E1 | `registry.py` still reads each harness's `contract_file` and `handoffs/*.json` as text (finding I-08); removing it needs a harness self-report, which is out of scope until approved | breaks if those files move | `registry.py`, `questions.py` | 3 | open: deferred by the user to a later phase |
| CHG-015 | E2 | `answers.json` of a discipline is written by its harness now (LF line endings); the coordinator wrote it with the platform's (CRLF on Windows). Content is identical | a diff tool shows a line-ending change once | harness `questionnaire apply --answers` | 3 | done: accepted |
| CHG-036 | E5 | Migration rows blocked by the restrictions of 2026-12-08 (no change of public contract, observable behaviour, public format or persisted data): H-01, H-03, H-16, H-06, H-08, H-09, H-10, H-13, H-14 (writes), H-17, H-18, I-08, I-09 (rest), the overwrite in place of H-11 and H-12, and Q-01 to Q-08 and L-01 to L-09 (frozen). Each needs a product or architecture decision, listed in `docs/specs/current-architectural-state.md` section 10. Nothing is left that can be reduced without breaking one restriction | the migration cannot go on without one of those decisions | `docs/specs/current-architectural-state.md`, ADRs 0004 to 0009 (proposed) | 1 | open |
| US-020 | E5 | Ownership steps 1 and 2 (migration matrix I-01..I-07, I-09, I-10): the coordinator writes nothing inside a harness and names no internal file; harnesses gain `import`, `questionnaire apply --answers`, `show` | one owner of the project, measured by `tests/test_ownership.py` | `calls.py`, `sync.py`, `forms.py`, `questions.py`, `projects.py`, `router.py`, `shared.py`, `registry.py`, 16 harnesses | 1 | done |
