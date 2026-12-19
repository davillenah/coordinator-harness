# Working rules of a project session

Written into every project by the coordinator (`new-project`, refreshed with `rules <project>`). They come from what went
wrong on real projects; each rule names the work it saves.

## Before starting

1. **Read what the user left in the project folder first**: templates (`00_plantillas`), libraries, examples, guide
   images, notes. They say how the deliverable must look; finding them after the work is done means doing it again.
2. **Update every harness before saying a harness lacks a feature**: pull each harness repository, and look at the
   branches of the other sessions (`git fetch --all`, `git branch -r`) and their backlogs. A feature often exists already,
   or is being built on another computer.
3. **Read the pending items of the project log** (`log <project> pending`) and the open matters of each discipline.

## While working

4. **Back up scripts with git, never with copies**: a project script lives in the project's own repository and every
   change is a commit. `script_v2.py`, `script_old.py` and copied folders lose which one is right.
5. **Write every finding, decision and request in the project log** (`log <project> add <kind> <title>`): one file per
   entry, with an identifier by date and time, so two sessions never take the same number.
6. **A gap in a harness goes to that harness's backlog**, not into a project script that works around it for one
   project only. The project script may bridge the gap until the harness has it, and says so.
7. **Never write a maker's or a supplier's name in a deliverable** unless the client asked for it; declare the words to
   keep out in `project.json` (`delivery_check.forbidden_words`).

## Before delivering

8. **Close every document** the chain writes into (`locks <project>`).
9. **Run the delivery check** (`delivery-check <project>`) and fix everything it finds before the issue.
10. **End each batch with the list of what waits for the user** (`log <project> pending`).
