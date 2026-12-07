"""Forms: HTML forms built from the questionnaire JSON of each discipline, one language per file.

Layout of a language folder (``es/``, ``en/``): the multidisciplinary form at its root and, at the root of each discipline
folder, the form of that discipline. The coordinator reads ``questions.json`` and ``answers.json``, never an HTML file:
the HTML is only an input device. Accepting a form means ``form-apply``: the answers become ``answers.json`` of each
discipline and the harness's own ``questionnaire apply`` copies them into its ``inputs/*.json``, which is all the
harness reads to run.
"""
import json
import subprocess
import sys
from pathlib import Path

from coordinator import projects
from coordinator.registry import CoordinatorError

QUESTIONS, ANSWERS = "questions.json", "answers.json"
TEXT_TYPES = ("text", "note")      # answers in the words of one language: never copied to another language folder

LANGUAGES = {
    "es": {"global": "formulario-multidisciplinario.html", "discipline": "formulario.html",
           "titles": {"global": "Formulario multidisciplinario", "discipline": "Formulario"},
           "ui": {"save": "Descargar answers.json", "load": "Cargar answers.json", "progress": "respondidas",
                  "gaps": "Datos que otra disciplina aún no publica (informativo)", "unit": "Unidad",
                  "why": "Por qué se pregunta", "proposed": "Propuesta", "done": "YA FUE CONTESTADO", "list": "Lista de números separados por coma"},
           "status": {"unpublished": "no publicado", "no-harness": "sin disciplina que responda", "ambiguous": "varias respuestas posibles"}},
    "en": {"global": "multidisciplinary-form.html", "discipline": "form.html",
           "titles": {"global": "Multidisciplinary form", "discipline": "Form"},
           "ui": {"save": "Download answers.json", "load": "Load answers.json", "progress": "answered",
                  "gaps": "Data another discipline does not publish yet (information)", "unit": "Unit",
                  "why": "Why it is asked", "proposed": "Proposal", "done": "ALREADY ANSWERED", "list": "Comma separated list of numbers"},
           "status": {"unpublished": "not published", "no-harness": "no discipline to answer", "ambiguous": "several possible answers"}},
}


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write(path, data):
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def _section(harness, directory, done):
    folder = directory / harness.questionnaire_dir
    saved = folder / ANSWERS
    return {"discipline": harness.discipline, "folder": harness.subfolder, "questions": _read(folder / QUESTIONS),
            "answers": _read(saved) if saved.is_file() else {}, "done": done.get(harness.subfolder, {})}


def answered(registry, project):
    """``{discipline folder: {question id: {"value": answer or None}}}`` over every language folder.

    A question counts as answered when any language folder has it applied or holds an answer for it. The value is shown
    only for answers that do not depend on a language; a text is never copied across languages."""
    found = {}
    for code, folder in projects.language_folders(project):
        for harness in registry.all():
            directory = folder / harness.subfolder / harness.questionnaire_dir if harness.questionnaire_dir else None
            if not directory or not (directory / QUESTIONS).is_file():
                continue
            questions = {q["id"]: q for q in _read(directory / QUESTIONS)}
            saved = _read(directory / ANSWERS) if (directory / ANSWERS).is_file() else {}
            for identifier, question in questions.items():
                if question.get("status") == "applied" or identifier in saved:
                    value = saved.get(identifier) if question.get("type") not in TEXT_TYPES else None
                    found.setdefault(harness.subfolder, {}).setdefault(identifier, {"value": value})
    return found


def _own_language_sections(registry, language_folder, done):
    return [_section(h, language_folder / h.subfolder, done) for h in registry.all()
            if h.questionnaire_dir and (language_folder / h.subfolder / h.questionnaire_dir / QUESTIONS).is_file()]


def _render(project_name, code, scope, title, sections, gaps):
    words = LANGUAGES[code]
    shown = [{"asking": a, "request": r, "status": words["status"].get(s, s)} for a, r, s in gaps]
    data = {"project": project_name, "language": code, "scope": scope, "title": title, "ui": words["ui"],
            "sections": sections, "gaps": shown}
    return (_TEMPLATE.replace("__LANG__", code).replace("__TITLE__", title)
            .replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))


def build(registry, project, gaps=()):
    """Write, in every language folder, the multidisciplinary form at its root and one form per discipline at the
    root of the discipline folder. ``gaps`` are ``(label, request, status)`` rows; a label ``es/photovoltaic`` belongs to
    the ``es`` folder. Returns the list of files written."""
    written, done = [], answered(registry, project)
    for code, folder in projects.language_folders(project):
        if code not in LANGUAGES:
            raise CoordinatorError(f"no wording for language {code!r}; available: {', '.join(LANGUAGES)}")
        words, sections = LANGUAGES[code], _own_language_sections(registry, folder, done)
        mine = [(label.split("/", 1)[-1], r, s) for label, r, s in gaps if label.split("/", 1)[0] == code]
        if not sections:
            continue
        target = folder / words["global"]
        target.write_text(_render(Path(project).name, code, "all", words["titles"]["global"], sections, mine), encoding="utf-8")
        written.append(target)
        for section in sections:
            single = folder / section["folder"] / words["discipline"]
            title = f'{words["titles"]["discipline"]} {section["discipline"]}'
            single.write_text(_render(Path(project).name, code, section["folder"], title, [section], []), encoding="utf-8")
            written.append(single)
    if not written:
        raise CoordinatorError("no discipline of this project has a questionnaire yet")
    return written


def _neutral(section_questions):
    """Ids of the questions whose answer does not depend on the language it is written in."""
    return {q["id"] for q in section_questions if q.get("type") not in TEXT_TYPES}


def apply_answers(registry, project, language, answers_file, runner=subprocess.run):
    """Accept a form: write each discipline's ``answers.json`` and let the harness check and apply it.

    The language folder of the form receives every answer. The other language folders receive only the answers that do not
    depend on a language (numbers, lists, choices); texts stay in their own language. Returns
    ``[(language, discipline folder, ok, message)]``."""
    folders = dict(projects.language_folders(project))
    if language not in folders:
        raise CoordinatorError(f"unknown language {language!r}; this project has: {', '.join(folders)}")
    given = _read(answers_file)
    report = []
    for code, folder in folders.items():
        for harness in registry.all():
            mine = given.get(harness.subfolder)
            directory = folder / harness.subfolder
            if not mine or not harness.questionnaire_dir or not (directory / harness.questionnaire_dir / QUESTIONS).is_file():
                continue
            if code != language:
                keep = _neutral(_read(directory / harness.questionnaire_dir / QUESTIONS))
                mine = {k: v for k, v in mine.items() if k in keep}
                if not mine:
                    continue
            _write(directory / harness.questionnaire_dir / ANSWERS, mine)
            done = runner([sys.executable, harness.entry, "questionnaire", str(directory.resolve()), "apply"],
                          cwd=harness.directory, capture_output=True, text=True)
            report.append((code, harness.subfolder, done.returncode == 0, (done.stdout or done.stderr).strip()))
    if not report:
        raise CoordinatorError("the answers file names no discipline of this project")
    return report


_TEMPLATE = """<!DOCTYPE html>
<html lang="__LANG__"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
body{font-family:system-ui,sans-serif;max-width:60rem;margin:1.5rem auto;padding:0 1rem;color:#1c2330;background:#f7f8fa}
h1{font-size:1.4rem}h2{font-size:1.15rem;margin-top:2rem;border-bottom:2px solid #c9d1de;padding-bottom:.3rem}
.q{background:#fff;border:1px solid #d6dce6;border-radius:.5rem;padding:.8rem 1rem;margin:.7rem 0}
.q{position:relative}.q.done{border-left:5px solid #2e8b57}.q.locked{background:#fdf1f1;border-color:#d99}
.mark{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:1.9rem;font-weight:800;letter-spacing:.12em;color:rgba(200,0,0,.38);transform:rotate(-6deg);pointer-events:none;text-align:center}
.q label{font-weight:600;display:block;margin-bottom:.3rem}
.help,.why,.meta{font-size:.85rem;color:#566074;margin:.2rem 0}input,select,textarea{font:inherit;padding:.3rem;max-width:100%}
.bar{position:sticky;top:0;background:#f7f8fa;padding:.5rem 0;display:flex;gap:.8rem;align-items:center;flex-wrap:wrap}
button{font:inherit;padding:.4rem .9rem;border-radius:.4rem;border:1px solid #8a96ab;background:#fff;cursor:pointer}
.gap{background:#fff7e0;border:1px solid #e4c565;border-radius:.5rem;padding:.5rem .8rem;margin:.4rem 0}
</style></head><body>
<h1 id="title"></h1>
<div class="bar"><span id="progress"></span><button id="save"></button>
<label><button id="loadbtn"></button><input type="file" id="load" accept=".json" hidden></label></div>
<div id="gaps"></div><div id="form"></div>
<script>
const D = __DATA__;
const lang = D.language;
const T = {[lang]: D.ui};
const KEY = "mdform-" + D.project + "-" + D.language + "-" + D.scope;
const stored = JSON.parse(localStorage.getItem(KEY) || "{}");
const answers = {};
D.sections.forEach(s => { answers[s.folder] = Object.assign({}, s.answers, stored[s.folder] || {}); });
const text = v => (v && typeof v === "object") ? (v[lang] || "") : (v || "");
const el = (tag, attrs, ...kids) => { const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
  kids.forEach(k => e.append(k)); return e; };
function remember() { localStorage.setItem(KEY, JSON.stringify(answers)); count(); }
function widget(folder, q, done) {
  const value = done && done.value !== null && done.value !== undefined ? done.value : answers[folder][q.id];
  const set = v => { if (v === null || v === "" || (Array.isArray(v) && !v.length)) delete answers[folder][q.id];
    else answers[folder][q.id] = v; remember(); box.className = "q" + (answers[folder][q.id] !== undefined ? " done" : ""); };
  let input;
  if (q.type === "choice") {
    input = el("select"); input.append(el("option", {value: ""}, "-"));
    (q.options || []).forEach(o => { const op = el("option", {value: o.value}, text(o.label)); if (o.value === value) op.selected = true; input.append(op); });
    input.onchange = () => set(input.value || null);
  } else if (q.type === "number") {
    input = el("input", {type: "number", step: "any"}); if (value !== undefined) input.value = value;
    input.oninput = () => set(input.value === "" ? null : Number(input.value));
  } else if (q.type === "list") {
    input = el("input", {type: "text", placeholder: T[lang].list}); if (value) input.value = value.join(", ");
    input.oninput = () => set(input.value.trim() ? input.value.split(",").map(x => Number(x.trim())).filter(x => !isNaN(x)) : null);
  } else {
    input = el("textarea", {rows: 2, cols: 50}); if (value) input.value = value;
    input.oninput = () => set(input.value.trim() || null);
  }
  const box = el("div", {class: "q" + (value !== undefined ? " done" : "") + (done ? " locked" : "")}, el("label", {}, text(q.label)), input);
  if (done) { input.disabled = true;
    box.append(el("div", {class: "mark"}, T[lang].done)); }
  if (q.unit) box.append(el("div", {class: "meta"}, T[lang].unit + ": " + q.unit));
  if (q.help) box.append(el("div", {class: "help"}, text(q.help)));
  if (q.why) box.append(el("div", {class: "why"}, T[lang].why + ": " + text(q.why)));
  if (q.proposed) box.append(el("div", {class: "meta"}, T[lang].proposed + ": " + JSON.stringify(q.proposed)));
  return box;
}
function count() {
  let n = 0, total = 0;
  D.sections.forEach(s => s.questions.forEach(q => { total++; if ((s.done || {})[q.id] || answers[s.folder][q.id] !== undefined) n++; }));
  document.getElementById("progress").textContent = n + " / " + total + " " + T[lang].progress;
}
function draw() {
  const t = T[lang]; document.documentElement.lang = lang;
  document.getElementById("title").textContent = D.title + " - " + D.project;
  document.getElementById("save").textContent = t.save; document.getElementById("loadbtn").textContent = t.load;
  const gaps = document.getElementById("gaps"); gaps.replaceChildren();
  if (D.gaps.length) { gaps.append(el("h2", {}, t.gaps));
    D.gaps.forEach(g => gaps.append(el("div", {class: "gap"}, g.asking + " -> " + g.request + " (" + g.status + ")"))); }
  const form = document.getElementById("form"); form.replaceChildren();
  D.sections.forEach(s => { form.append(el("h2", {}, s.discipline));
    s.questions.forEach(q => form.append(widget(s.folder, q, (s.done || {})[q.id]))); });
  count();
}
document.getElementById("save").onclick = () => {
  const blob = new Blob([JSON.stringify(answers, null, 1)], {type: "application/json"});
  const a = el("a", {href: URL.createObjectURL(blob), download: "answers.json"}); a.click(); };
document.getElementById("loadbtn").onclick = e => { e.preventDefault(); document.getElementById("load").click(); };
document.getElementById("load").onchange = ev => ev.target.files[0].text().then(t => {
  const given = JSON.parse(t); for (const k of Object.keys(given)) answers[k] = Object.assign(answers[k] || {}, given[k]);
  remember(); draw(); });
draw();
</script></body></html>
"""
