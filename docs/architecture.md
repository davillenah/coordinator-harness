# Architecture

```
291-harnesses/
  coordinator-harness/   registry, contract check, routing (this one)
  pv-harness/            photovoltaic design        (independent)
  modeler3d-harness/     neutral 3D model, backends (independent)
```
- Independence: no harness imports another or the coordinator; the only shared agreement is the communication contract
  (`docs/communication-contract.md` in each harness, same major version).
- `registry.py` reads the contract version of each harness as text, never by importing it.
- `envelope.py` is the coordinator's own reader of the contract, so it validates without harness code.
- `router.py` runs the source's `handoff` in a subprocess and copies the checked envelope to the mailbox.
- `questions.py` routes questions (contract 1.1 `requests`): each request names an output and the discipline that should
  publish it. The coordinator reads every harness's profile files as text (the catalog of publishable names) and reports
  per request: `answerable` (harness + profile), `ambiguous`, `unpublished` (the discipline exists but does not publish
  that name: a gap), or `no-harness`. With `--project DIR`, answerable requests are delivered through `route` to the
  asking discipline's mailbox. Exit code 1 when any gap remains. New harnesses join by registry entry and profile files,
  with no coordinator change.
- `structure.py` + `structure.json`: the common skeleton every domain harness follows (files, folders, package layout,
  top-level commands). `python harness.py structure` reads each harness (its folders and its own `--help`) and lists what
  differs; exit code 1 when any harness deviates. A new harness copies the skeleton and runs this check before it is
  registered. Code is not shared (ADR 0002): only the shape is.
- `projects.py`: projects live outside every harness, in `00-projects/<project-id>/` (registry key `projects`; on the
  owner's machine `../00-projects-harness`, its own repository, whose hidden folders are not projects):
  `project.json` (id, kind `real` or `fictitious`), `00_inputs/` or `00_Datos_de_entradas/` (data shared by all
  disciplines), one sub-folder per discipline named like the registry's `discipline` (the harness's own project), and
  `exchange/` (envelopes routed between disciplines). A harness keeps only its own `simulations/`. `route` and
  `questions` leave envelopes in the owning project's `exchange/` when the project path is inside `00-projects`.
  Commands: `projects`, `new-project <id> --kind real|fictitious`.
- Dynamic communication in a project: `link` records `{from, to, profile}` in the project's `project.json`; `sync`
  runs each link (the source's `handoff`, contract check, copy to `exchange/` only when the `revision` hash changed) and
  asks the target's harness (`import`) to list the envelope under its own `imports`; `ask` asks every discipline's harness
  for its open `requests` (`show requests`) and says who can answer each one or that nobody publishes it (a gap). Gaps that
  need a change in a harness go to that harness's `docs/agile/PRODUCT_BACKLOG.md`, never into its code from here.
- Languages: a project may declare `languages` (e.g. `["es", "en"]`) in its `project.json`; each language folder then holds a
  full copy (`00_inputs` or `00_Datos_de_entradas`, one folder per discipline, `exchange/`). `links` stay at the project
  root and run in every language folder. The registry's optional `folder` names a harness's folder in a project
  (`3d_model` for the modeller). Whether a harness has a questionnaire is what it answers to `show questions`.
- Forms: `form <project>` writes, in each language folder, ONE form at its root, the multidisciplinary one
  (`formulario-multidisciplinario.html` / `multidisciplinary-form.html`), with every question of every discipline. Each file holds one language only (wording in `forms.LANGUAGES`),
  is built from what each harness reports with `show questions` and `show answers` (never from another HTML) and works
  offline. Accepting a form is `form-apply <project> <language> answers.json`: each discipline's answers are handed to its
  harness in a file of ours (`questionnaire apply --answers`), which validates and saves them and writes its inputs, and every
  form is rebuilt. Synchronisation between languages: a question answered in any language folder shows
  in every form as answered (red watermark `YA FUE CONTESTADO` / `ALREADY ANSWERED`, input locked). Numbers, lists and choices
  are mirrored into the other language's inputs; free texts stay in the language they were written in.
  The coordinator never checks or edits engineering values itself. Harnesses without a questionnaire are skipped.
- Hidden folders: each harness keeps its own hidden folder (`.pvharness`, `.modeler3d`) inside each discipline folder of
  each language: project file, inputs, questionnaire data, cache and build. They are the harness's territory: the
  coordinator never opens, writes, links, moves or removes anything there and never names those folders. An earlier version
  linked them to `.project/<discipline folder>/`; `separate <project> [--discipline <name>]` only lists links it finds.
  Whether a discipline has a project is what its harness answers to `show project`.
- The job (`jobs.py`, US-021): the client's delivery folder, apart from the project (the workshop where the disciplines
  work). The project's `project.json` keeps one job per language (`jobs`, command `job`); a job inside the project folder
  is refused. `layout`, `publish` and `issue` ask every discipline with a project in that language to act on the job, by
  its own command line (`layout <job>`, `run <discipline folder> --job <job>`, `issue <discipline folder> --job <job>`). The
  harness decides what it writes there; the coordinator writes nothing in the job. What a harness offers is read from its
  own `--help` (command and `--job` option); a harness without it is reported as skipped (ADR 0006 alternative B, ADR 0009).
- The door into a harness (`calls.py`): its own command line only. Used: `handoff` (the line `written: <path>` says which
  file it wrote), `import`, `questionnaire apply --answers`, `show project|questions|answers|requests`. Guarded by
  `tests/test_ownership.py` (an audit hook sees every write the coordinator makes; none may land inside a discipline folder;
  no module names a harness-internal file). Still read as text, by decision: each harness's `contract_file` and profile files (CHG-014).
