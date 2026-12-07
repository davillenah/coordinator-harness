# Product backlog

Single list of pending work. `US` is a user story, `CHG` a change left open by an earlier modification.
Priority: 1 highest. Status: open, in progress, blocked, done. No project data here.

## Epics
- E1 Registry, contract checks and routing between harnesses.
- E2 Projects, languages, forms and the shared folder.
- E3 Governance and structure of every harness.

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
