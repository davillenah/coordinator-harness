# coordinator-harness

Talks between independent harnesses. Each harness (`pv-harness`, `modeler3d-harness`, ...) lives in its own folder with
its own repository, tests and rules; this one only knows where they are and moves versioned envelopes between them.

```
python harness.py list                      # harnesses, contract versions, handover profiles
python harness.py check                     # all present, same contract major version
python harness.py structure                 # every harness has the same skeleton
python harness.py projects                  # projects in ../00-projects and their disciplines
python harness.py new-project <id> --kind real|fictitious
python harness.py link <project> <source-discipline> <target-discipline> --profile <name>
python harness.py sync <project>            # run each link; deliver and add imports only when the data changed
python harness.py ask <project>             # open questions of every discipline and who can answer them
python harness.py form <project>             # the one multidisciplinary form per language, at the language root
python harness.py form-apply <project> <language> answers.json   # accept: hand each harness its answers, resync all forms
python harness.py separate <project> [--discipline <name>]   # list links found inside discipline folders (changes nothing)
python harness.py discover <project> [--language en]   # from discovery/facts.json: class, disciplines, missing facts, gates
python harness.py job <project> <job-folder> --language es   # record the client's delivery folder (the job)
python harness.py layout <project>          # each discipline creates its folders in the job
python harness.py publish <project>         # each discipline runs and writes its editable documents in the job
python harness.py issue <project> --rev 0 [--code TASK-LOCATION-SO] [--preliminary]   # each discipline issues its part
python harness.py route pv-harness modeler3d-harness <pv-project-dir> --profile cad-bim
python harness.py questions <envelope-with-requests.json> [--project <answering-project-dir>]
```
`route` runs the source harness's own `handoff` command, validates the envelope against the contract
(`revision` hash, names, units, major version) and leaves it in `mailbox/<source>-to-<target>/`. The target then lists
that file under `imports` (`import` command of the target harness); the coordinator never edits a harness's files.

Adding a harness: add one entry to `harnesses.json`. Tests: `PYTHONPATH=src python -m unittest discover -s tests -t .`
See `docs/architecture.md`.
