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
- `projects.py`: projects live outside every harness, in `00-projects/<project-id>/` (registry key `projects`):
  `project.json` (id, kind `real` or `fictitious`), `00_inputs/` or `00_Datos_de_entradas/` (data shared by all
  disciplines), one sub-folder per discipline named like the registry's `discipline` (the harness's own project), and
  `exchange/` (envelopes routed between disciplines). A harness keeps only its own `simulations/`. `route` and
  `questions` leave envelopes in the owning project's `exchange/` when the project path is inside `00-projects`.
  Commands: `projects`, `new-project <id> --kind real|fictitious`.
- Dynamic communication in a project: `link` records `{from, to, profile}` in the project's `project.json`; `sync`
  runs each link (the source's `handoff`, contract check, copy to `exchange/` only when the `revision` hash changed) and
  lists the envelope under the target's `imports`, a project file, never harness code; `ask` reads every discipline's
  `exchange.json`, merges the `requests` and says who can answer each one or that nobody publishes it (a gap). Gaps that
  need a change in a harness go to that harness's `docs/agile/PRODUCT_BACKLOG.md`, never into its code from here.
- Languages: a project may declare `languages` (e.g. `["es", "en"]`) in its `project.json`; each language folder then holds a
  full copy (`00_inputs` or `00_Datos_de_entradas`, one folder per discipline, `exchange/`). `links` stay at the project
  root and run in every language folder. The registry's optional `folder` names a harness's folder in a project
  (`3d_model` for the modeller), `questionnaire_dir` marks harnesses that have a questionnaire.
- Forms: `form <project>` writes, in each language folder, the multidisciplinary form at its root
  (`formulario-multidisciplinario.html` / `multidisciplinary-form.html`) and, at the root of each discipline folder, the form
  of that discipline (`formulario.html` / `form.html`). Each file holds one language only (wording in `forms.LANGUAGES`),
  is built from the discipline's `questionnaire/questions.json` and `answers.json` (never from another HTML) and works
  offline. Accepting a form is `form-apply <project> <language> answers.json`: the answers become `answers.json` of each
  discipline, the harness's own `questionnaire apply` validates them and writes its `inputs/*.json` (all the harness reads
  to run), and every form is rebuilt. Synchronisation between languages: a question answered in any language folder shows
  in every form as answered (red watermark `YA FUE CONTESTADO` / `ALREADY ANSWERED`, input locked). Numbers, lists and choices
  are mirrored into the other language's inputs; free texts stay in the language they were written in.
  The coordinator never checks or edits engineering values itself. Harnesses without a questionnaire are skipped.
- Shared project folder: what belongs to the project and not to a language lives once in `<project>/.project/<discipline folder>/`
  (cache, build, manifests: the hidden folder each harness keeps, `.pvharness` or `.modeler3d`). `share <project>` (also run by
  `sync` and `form`) absorbs the existing hidden folders into it, never overwriting content that differs, and replaces each one
  by a link (a junction on Windows) to the shared copy, so the harnesses work unchanged and nothing is duplicated between
  languages (the Spanish build is `build/`, the English one `build/en/`). Language-specific content (inputs, forms,
  exchange envelopes) stays in each language folder.
