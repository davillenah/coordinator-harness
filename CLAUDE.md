# coordinator-harness: rules for every agent and contributor

Coordinates independent harnesses (`pv-harness`, `modeler3d-harness`, ...). Python 3.11+, standard library only.

1. The whole harness is in English: code, identifiers, comments, tests, documentation, file and folder names.
   **Every terminal conversation with the user is in Spanish.**
2. The coordinator never imports code from a harness and never writes inside one. It talks to each harness only through
   its command line (`python harness.py ...`) and the versioned communication contract (envelope files).
3. No harness knows the coordinator or another harness. Each one runs, tests and is versioned alone.
4. The registry (`harnesses.json`) is the only place that knows where harnesses live and which profiles they offer.
5. Domain decisions (engineering, geometry) never live here: the coordinator transports, validates and reports.
6. The coordinator holds no project data. `mailbox/` is transient and not versioned.
7. Every change ships with tests; all tests pass before the work is called done.
8. No agent approves engineering. A licensed professional signs.

## Simulations and projects
Problems met while simulating or building (tool not open, missing command, wrong path, derivable data) are solved by the agent, not handed to the user. The closing report is the result shown plus the problems found and fixed. The user is asked only for project data that cannot be derived or sourced; engineering values are never invented. Before delivering, the result is checked in every format the user will open (each tool's own view), not in one.

## Git
**IMPORTANT. Parallel sessions.** Several sessions may work on this repository at once, so: `git pull` before starting; each session works on its own branch (named after the backlog item) or in its own `git worktree`, never directly on `main` and never two sessions in the same folder; every session ends with a commit on its branch, even of unfinished work (the user asked for this), so no change is left uncommitted between sessions; never change the line endings of a file you edit (files are kept byte for byte: CRLF stays CRLF, LF stays LF); one change repeated across many harnesses is made by one session only; `docs/agile/SPRINT_LOG.md` merges by union, so add entries and never rewrite earlier ones.
**IMPORTANT. Pull before push, every branch.** Before every push: `git fetch --all --prune`, then `git pull` of the branch (fast-forward or merge, never `--force`). Fetch every branch of `origin` and keep a local branch for each one; push every branch, so that GitHub and every computer hold the same branches and the same commits.
