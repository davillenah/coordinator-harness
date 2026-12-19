"""Command line of the coordinator."""
import argparse
import json
import sys
from pathlib import Path

from coordinator import delivery, discovery, forms, jobs, locks, projectlog, projects, questions, requirements, router, shared, structure, sync
from coordinator.registry import CoordinatorError, Registry

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "harnesses.json"
MAILBOX = ROOT / "mailbox"
STANDARD = ROOT / "structure.json"


def _parser():
    parser = argparse.ArgumentParser(prog="coordinator", description="Coordinator of independent harnesses")
    parser.add_argument("--registry", default=str(REGISTRY))
    parser.add_argument("--workspace", help="folder that holds the harnesses (default: the registry's)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="harnesses, where they are, their contract version and handover profiles")
    commands.add_parser("check", help="every harness is present and they speak the same contract major version")
    route = commands.add_parser("route", help="ask SOURCE for a handover and leave it in the mailbox for TARGET")
    route.add_argument("source")
    route.add_argument("target")
    route.add_argument("project", help="project directory of SOURCE, already run")
    route.add_argument("--profile", required=True, help="handover profile of SOURCE (normally the target's consumer name)")
    commands.add_parser("structure", help="compare every harness with the common structure standard (structure.json)")
    needs = commands.add_parser("requirements", help="the complete list of requirements of every harness: modules, inputs, data each needs and publishes, and gaps")
    needs.add_argument("--write", action="store_true", help="also write knowledge/requirements.json and docs/requirements.md")
    commands.add_parser("projects", help="projects (outside every harness) and the disciplines each one has")
    new = commands.add_parser("new-project", help="create an empty project folder in the projects folder")
    new.add_argument("id")
    new.add_argument("--kind", choices=projects.KINDS, required=True)
    new.add_argument("--languages", nargs="*", default=[], help="language folders, e.g. es en (each holds a full copy)")
    link = commands.add_parser("link", help="declare that a project's discipline SOURCE feeds discipline TARGET")
    link.add_argument("project")
    link.add_argument("source", help="discipline of the harness that publishes")
    link.add_argument("target", help="discipline of the harness that consumes")
    link.add_argument("--profile", required=True)
    sync_ = commands.add_parser("sync", help="run every declared link of a project and update the imports of the targets")
    sync_.add_argument("project")
    pending = commands.add_parser("ask", help="open questions of every discipline of a project and who can answer them")
    pending.add_argument("project")
    form = commands.add_parser("form", help="write, per language folder, the one multidisciplinary form (HTML at its root)")
    form.add_argument("project")
    applying = commands.add_parser("form-apply", help="accept a form: give each discipline's answers to its harness, which saves and applies them to its input JSON")
    applying.add_argument("project")
    applying.add_argument("language", help="language of the form the answers come from (es, en)")
    applying.add_argument("answers", help="answers.json downloaded from the form")
    separate = commands.add_parser("separate", help="list the links found inside discipline folders (nothing is changed)")
    separate.add_argument("project")
    separate.add_argument("--discipline", help="only this discipline")
    found = commands.add_parser("discover", help="from the facts of a project: its class, the disciplines that take part, missing facts and gates")
    found.add_argument("project", help="project id, or a facts file")
    found.add_argument("--language", default="es", choices=sorted(discovery.WORDS))
    job = commands.add_parser("job", help="record (or show) the job folder of a project: the client's folder, apart from the project")
    job.add_argument("project")
    job.add_argument("folder", nargs="?", help="job folder; without it, the recorded ones are shown")
    job.add_argument("--language", help="language of that job (needed when the project has several)")
    commands.add_parser("locks", help="documents of a project and its jobs held open by an office or CAD program").add_argument("project")
    _log_parser(commands)
    commands.add_parser("rules", help="write or refresh the working rules of a project session in the project").add_argument("project")
    commands.add_parser("delivery-check", help="check a project before it goes to the client: held documents, XREFs, forbidden "
                        "words, and each harness's own check").add_argument("project")
    tree = commands.add_parser("layout", help="ask each discipline to create its folders in the job of each language")
    tree.add_argument("project")
    publishing = commands.add_parser("publish", help="ask each discipline to run and write its editable documents in the job")
    publishing.add_argument("project")
    publishing.add_argument("--offline", action="store_true", help="the harnesses use only their cached external data")
    issuing = commands.add_parser("issue", help="ask each discipline to issue its part of a revision in the job")
    issuing.add_argument("project")
    issuing.add_argument("--rev", default="0", help="revision number")
    issuing.add_argument("--code", help="client code of the documents (TASK-LOCATION-SO)")
    issuing.add_argument("--preliminary", action="store_true", help="issue projects that are still drafts")
    issuing.add_argument("--no-office", action="store_true", help="the harnesses do not use Word or Excel")
    ask = commands.add_parser("questions", help="match the requests of an envelope with what other harnesses can publish")
    ask.add_argument("envelope", help="envelope file that carries `requests`")
    ask.add_argument("--project", help="project directory of the answering harness; with it, answerable requests are delivered")
    return parser


def _list(registry, arguments):
    for harness in registry.all():
        version = harness.contract_version() if harness.exists else "-"
        print(f"{harness.id:20} {harness.discipline:14} contract {version:5} profiles: {', '.join(harness.profiles()) or '-'}"
              f"{'' if harness.exists else '  [MISSING]'}")
    return 0


def _check(registry, arguments):
    missing = [h.id for h in registry.all() if not h.exists]
    if missing:
        print(f"missing: {', '.join(missing)}")
        return 1
    majors = {h.id: h.contract_version().split(".")[0] for h in registry.all()}
    if len(set(majors.values())) != 1:
        print(f"contract major versions differ: {majors}")
        return 1
    print(f"ok: {len(majors)} harnesses, contract major {next(iter(majors.values()))}")
    return 0


def _projects(registry, arguments):
    for project_id, kind, found in projects.listing(_root(registry), registry):
        print(f"{project_id:34} {kind:10} disciplines: {', '.join(found) or '-'}")
    return 0


def _new_project(registry, arguments):
    folder = projects.create(_root(registry), arguments.id, arguments.kind, arguments.languages)
    print(f"created {folder}; each discipline's harness project goes in its own sub-folder (e.g. photovoltaic/)")
    return 0


def _link(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    harnesses = {h.discipline: h for h in registry.all()}
    for name in (arguments.source, arguments.target):
        if name not in harnesses:
            raise CoordinatorError(f"unknown discipline {name!r}; known: {', '.join(harnesses)}")
    if arguments.profile not in harnesses[arguments.source].profiles():
        raise CoordinatorError(f"{arguments.source} has no profile {arguments.profile!r}")
    print(projects.add_link(folder, arguments.source, arguments.target, arguments.profile))
    return 0


def _sync(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    results = sync.sync(registry, folder)
    for r in results:
        print(f"{(r.language + ': ') if r.language else ''}{r.source} -> {r.target} [{r.profile}]: {r.state} {r.detail}")
    return 1 if any(r.state == "failed" for r in results) else 0


def _ask(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    rows = questions.ask_project(folder, registry)
    if not rows:
        print("no open questions")
        return 0
    gaps = 0
    for asking, a in rows:
        who = f"{a.harness} (profile {a.profile})" if a.status == "answerable" else a.status
        gaps += a.status != "answerable"
        print(f"{asking} asks {a.request} of {a.harness or '-'}: {who}")
    return 1 if gaps else 0


def _separate(registry, arguments):
    for path, state in shared.separate(registry, projects.project_dir(_root(registry), arguments.project),
                                       arguments.discipline):
        print(f"{state}: {path} (left as it is: the coordinator does not change harness folders)")
    return 0


def _gaps(registry, folder):
    return [(label, a.request, a.status) for label, a in questions.ask_project(folder, registry) if a.status != "answerable"]


def _form(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    for path in forms.build(registry, folder, _gaps(registry, folder)):
        print(path)
    return 0


def _form_apply(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    failed = 0
    for code, name, ok, text in forms.apply_answers(registry, folder, arguments.language, arguments.answers):
        failed += not ok
        print(f"{code}/{name}: {'inputs written' if ok else 'FAILED'} - {text.splitlines()[-1] if text else ''}")
    for path in forms.build(registry, folder, _gaps(registry, folder)):
        print(f"form updated: {path}")
    return 1 if failed else 0


def _discover(registry, arguments):
    source = Path(arguments.project)
    if not source.is_file():
        source = projects.project_dir(_root(registry), arguments.project)
    rows, inputs = discovery.facts_of(source)
    print("\n".join(discovery.report(rows, inputs, discovery.Rules(), arguments.language)))
    return 0


def _job(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    if arguments.folder:
        code, path = jobs.set_job(folder, arguments.folder, arguments.language)
        print(f"job{' ' + code if code else ''}: {path}")
        return 0
    declared = jobs.jobs_of(folder)
    for code, path in declared.items():
        print(f"job{' ' + code if code else ''}: {path}{'' if path.is_dir() else '  (not created yet: layout)'}")
    if not declared:
        print("no job folder recorded")
    return 0


def _steps(steps):
    for step in steps:
        print(f"{(step.language + '/') if step.language else ''}{step.discipline}: {step.state} {step.detail}".rstrip())
    return 1 if any(step.state == "failed" for step in steps) else 0


def _layout(registry, arguments):
    return _steps(jobs.layout(registry, projects.project_dir(_root(registry), arguments.project)))


def _log_parser(commands):
    """The log of a project, one file per entry, safe for parallel sessions (CHG-052)."""
    log = commands.add_parser("log", help="the project log: add an entry, list it, or list what waits for the user")
    log.add_argument("project")
    steps = log.add_subparsers(dest="action", required=True)
    entry = steps.add_parser("add", help="write a new entry with an identifier no other session can take")
    entry.add_argument("kind", choices=sorted(projectlog.KINDS))
    entry.add_argument("title")
    entry.add_argument("--body", default="")
    entry.add_argument("--closes", nargs="*", default=[], help="identifiers of the pending items this entry settles")
    steps.add_parser("list", help="every entry, oldest first")
    steps.add_parser("pending", help="the pending items still open: the list for the user at the end of a batch")


def _log(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    if arguments.action == "add":
        print(f"written: {projectlog.add(folder, arguments.kind, arguments.title, arguments.body, arguments.closes)}")
        return 0
    found = projectlog.entries(folder) if arguments.action == "list" else projectlog.pending(folder)
    for e in found:
        print(f"{e['id']} | {e['kind']} | {e['title']}" + (f" (closes {', '.join(e['closes'])})" if e["closes"] else ""))
    if arguments.action == "pending" and not found:
        print("nothing waits for the user")
    return 0


def _locks(registry, arguments):
    """The documents held open, project and jobs (CHG-050); a non-zero exit when there is one."""
    folder = projects.project_dir(_root(registry), arguments.project)
    held = locks.locked_files([folder, *jobs.jobs_of(folder).values()])
    print(locks.describe(held) if held else "no document is held open")
    return 1 if held else 0


def _delivery_check(registry, arguments):
    """Every finding and every harness's check (CHG-051); a non-zero exit when anything is to fix."""
    steps, found = jobs.delivery_check(registry, projects.project_dir(_root(registry), arguments.project))
    print(delivery.describe(found) if found else "coordinator: nothing to fix in the job folders")
    return max(_steps(steps), 1 if found else 0)


def _rules(registry, arguments):
    print(f"written: {projects.write_rules(projects.project_dir(_root(registry), arguments.project))}")
    return 0


def _publish(registry, arguments):
    return _steps(jobs.publish(registry, projects.project_dir(_root(registry), arguments.project), arguments.offline))


def _issue(registry, arguments):
    folder = projects.project_dir(_root(registry), arguments.project)
    return _steps(jobs.issue(registry, folder, arguments.rev, arguments.code, arguments.preliminary, arguments.no_office))


def _root(registry):
    if not registry.projects:
        raise CoordinatorError("the registry has no `projects` folder")
    return registry.projects


def _mailbox(registry, project):
    return projects.mailbox_for(registry.projects, project, MAILBOX) if registry.projects else MAILBOX


def _route(registry, arguments):
    source, target = registry.get(arguments.source), registry.get(arguments.target)
    destination, names, changed = router.route(source, target, arguments.project, arguments.profile, _mailbox(registry, arguments.project))
    print(f"{'delivered' if changed else 'already up to date'} {len(names)} outputs: {destination}")
    print(f"to use them, list that file under `imports` in the {target.id} project.json")
    return 0


def _questions(registry, arguments):
    asking, _, answers = questions.resolve_all(arguments.envelope, registry)
    gaps = 0
    delivered = set()
    for a in answers:
        if a.status == "answerable":
            line = f"{a.request}: {a.harness} (profile {a.profile})"
            if arguments.project and (a.harness, a.profile) not in delivered:
                target = next((h for h in registry.by_discipline(asking)), None)
                if target is None:
                    raise CoordinatorError(f"no harness for discipline {asking!r} to receive the answer")
                destination, _, _ = router.route(registry.get(a.harness), target, arguments.project, a.profile, _mailbox(registry, arguments.project))
                delivered.add((a.harness, a.profile))
                line += f" -> {destination}"
            print(line)
        else:
            gaps += 1
            options = ", ".join(f"{h}/{p}" for h, p in a.candidates)
            print(f"{a.request}: {a.status}" + (f" ({options})" if options else (f" ({a.harness})" if a.harness else "")))
    return 1 if gaps else 0


def _structure(registry, arguments):
    spec, gaps = structure.load(STANDARD), 0
    rows = [("coordinator-harness (this one)", structure.check_common(ROOT, spec))]
    rows += [(harness.id, structure.check(harness, spec)) for harness in registry.all()]
    for name, missing in rows:
        gaps += len(missing)
        print(f"{name}: {'conforms' if not missing else f'{len(missing)} differences'}")
        for item in missing:
            print(f"  missing {item}")
    return 1 if gaps else 0


def _requirements(registry, arguments):
    catalogue = requirements.collect(registry)
    t = catalogue["totals"]
    print(f"{t['harnesses']} harnesses, {t['modules']} modules, {t['inputs']} input fields, {t['data']} data, {t['gaps']} gaps")
    for key in catalogue["gaps"]:
        print(f"  gap {key}: required by {', '.join(catalogue['data'][key]['required_by'])}")
    if arguments.write:
        (ROOT / "knowledge" / "requirements.json").write_text(json.dumps(catalogue, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        (ROOT / "docs" / "requirements.md").write_text(requirements.markdown(catalogue), encoding="utf-8")
        print("written: knowledge/requirements.json, docs/requirements.md")
    return 0


HANDLERS = {"structure": _structure, "requirements": _requirements, "list": _list, "check": _check, "route": _route, "projects": _projects, "link": _link, "sync": _sync, "ask": _ask, "separate": _separate, "form": _form, "form-apply": _form_apply, "new-project": _new_project, "questions": _questions,
            "discover": _discover, "job": _job, "layout": _layout, "locks": _locks, "rules": _rules, "delivery-check": _delivery_check, "log": _log, "publish": _publish, "issue": _issue}


def main(argv=None):
    arguments = _parser().parse_args(argv)
    try:
        return HANDLERS[arguments.command](Registry.load(arguments.registry, arguments.workspace), arguments)
    except CoordinatorError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
