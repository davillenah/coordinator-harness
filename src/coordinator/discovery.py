"""Engineering discovery: from the facts known about a project, which disciplines take part, what is missing and which
gates and studies come first.

The rule base, the fact catalogue and the thresholds are data in ``knowledge/discovery`` (ported from EPC-291, pending
review). This module only evaluates them; it holds no engineering value of its own.

Semantics (draft of the rule base, PVW-22 and PVW-24):
- A fact is present when it has a value, or a list of values. A list of more than one value is a conflict: the fact
  then counts as missing for every rule, and blocks.
- When several rules set the state of one discipline, the strongest wins (``STRENGTH``). A discipline no rule sets is
  excluded because no fact calls for it.
- Rules that test the state of a discipline are evaluated again until nothing changes.
- A threshold with no value fails only when the fact it tests is present.
- When several classification rules hold, the last one in the rule base names the project (the broader classes come
  last); the others stay as secondary labels.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

from coordinator.registry import CoordinatorError

FOLDER = Path(__file__).resolve().parents[2] / "knowledge" / "discovery"
STRENGTH = ("core", "conditional", "limited", "interface_only", "not_applicable", "excluded")
STATE_ACTIONS = {"activate": "core", "conditional": "conditional", "limited": "limited", "interface_only": "interface_only",
                 "exclude": "excluded"}
MAX_PASSES = 20


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass
class Result:
    classification: list = field(default_factory=list)
    disciplines: dict = field(default_factory=dict)  # discipline -> state
    reasons: dict = field(default_factory=dict)  # discipline -> rule ids
    needed: dict = field(default_factory=dict)  # fact -> blocking
    contradictions: set = field(default_factory=set)
    gates: list = field(default_factory=list)
    studies: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    fired: list = field(default_factory=list)

    @property
    def label(self):
        return self.classification[-1] if self.classification else None

    def state(self, discipline):
        return self.disciplines.get(discipline, "excluded")

    def missing(self, facts, blocking):
        """Needed facts that are absent or conflicted, blocking or only refinable."""
        return sorted(k for k, b in self.needed.items() if b == blocking and not facts.present(k))


class Facts:
    """The facts of a project: ``[{"key", "status", "value" | "values"}]``."""

    def __init__(self, rows):
        self.rows = {r["key"]: r for r in rows if r.get("status") != "unknown"}

    def _values(self, key):
        row = self.rows.get(key)
        if row is None:
            return []
        return list(row["values"]) if "values" in row else [row["value"]]

    def conflict(self, key):
        return len(self._values(key)) > 1

    def present(self, key):
        return len(self._values(key)) == 1

    def value(self, key):
        return self._values(key)[0] if self.present(key) else None


class Rules:
    def __init__(self, folder=FOLDER):
        self.folder = Path(folder)
        self.entries = read_json(self.folder / "rules.json")["entries"]
        self.thresholds = {t["id"]: t for t in read_json(self.folder / "thresholds.json")["entries"]}
        self.catalogue = {f["key"]: f for f in read_json(self.folder / "fact_catalogue.json")["entries"]}
        self.studies = {x["id"]: x for x in read_json(self.folder / "studies.json")["entries"]}
        vocabulary = read_json(self.folder / "vocabulary.json")
        self.names = {x["id"]: x["name"] for x in (*vocabulary["disciplines"], *vocabulary["suppliers"])}

    def name(self, ident, language):
        return self.names.get(ident, {}).get(language, ident)

    def choices(self, key):
        """The values the rules compare ``key`` with: the answers a choice fact may take."""
        found = set()

        def walk(condition):
            for part in condition.get("all", []) + condition.get("any", []) + ([condition["not"]] if "not" in condition else []):
                walk(part)
            if condition.get("fact") == key and "equals" in condition:
                found.add(condition["equals"])

        for rule in self.entries:
            walk(rule["when"])
        return sorted(found, key=str)


def evaluate(facts, rules, threshold_values=None):
    """The discovery result of ``facts`` under ``rules``; ``threshold_values`` stands for owner values not yet given."""
    values = dict(threshold_values or {})
    result, fired = Result(), set()
    for _ in range(MAX_PASSES):
        changed = False
        for rule in rules.entries:
            if rule["id"] in fired or not _holds(rule["when"], facts, result, rules, values):
                continue
            fired.add(rule["id"])
            result.fired.append(rule["id"])
            changed = True
            for action in rule["then"]:
                _apply(action, rule["id"], result)
        if not changed:
            order = [a["label"] for rule in rules.entries for a in rule["then"] if a["do"] == "classify_as"]
            result.classification.sort(key=order.index)
            return result
    raise CoordinatorError("discovery: the rules did not settle; a rule depends on its own result")


def _holds(condition, facts, result, rules, values):
    if "all" in condition:
        return all(_holds(c, facts, result, rules, values) for c in condition["all"])
    if "any" in condition:
        return any(_holds(c, facts, result, rules, values) for c in condition["any"])
    if "not" in condition:
        return not _holds(condition["not"], facts, result, rules, values)
    if "discipline" in condition:
        return result.state(condition["discipline"]) in condition["state_in"]
    key = condition["fact"]
    if "conflict" in condition:
        return facts.conflict(key) == condition["conflict"]
    if "present" in condition:
        return facts.present(key) == condition["present"]
    if "equals" in condition:
        return facts.present(key) and facts.value(key) == condition["equals"]
    if "above" in condition:
        if not facts.present(key):
            return False
        return float(facts.value(key)) > _threshold(condition["above"], rules, values)
    raise CoordinatorError(f"discovery: unknown condition {sorted(condition)}")


def _threshold(ident, rules, values):
    if ident in values:
        return float(values[ident])
    if ident not in rules.thresholds:
        raise CoordinatorError(f"discovery: unknown threshold {ident}")
    value = rules.thresholds[ident].get("value")
    if value is None:
        raise CoordinatorError(f"discovery: threshold {ident} has no value yet: the owner must set it (owner decision pending)")
    return float(value)


def _apply(action, rule_id, result):
    kind = action["do"]
    if kind in STATE_ACTIONS:
        discipline, state = action["discipline"], STATE_ACTIONS[kind]
        current = result.disciplines.get(discipline)
        if current is None or STRENGTH.index(state) < STRENGTH.index(current):
            result.disciplines[discipline] = state
        result.reasons.setdefault(discipline, []).append(rule_id)
    elif kind == "classify_as":
        if action["label"] not in result.classification:
            result.classification.append(action["label"])
    elif kind in ("need_fact", "flag_contradiction"):
        result.needed[action["fact"]] = result.needed.get(action["fact"], False) or action["blocking"]
        if kind == "flag_contradiction":
            result.contradictions.add("conflicting_facts")
    elif kind == "flag_other_type_requirement":
        result.contradictions.add("other_type_requirement")
    elif kind == "open_gate":
        if action["gate"] not in result.gates:
            result.gates.append(action["gate"])
    elif kind == "require_study":
        if action["study"] not in result.studies:
            result.studies.append(action["study"])
    elif kind == "record_assumption":
        result.assumptions.append(action["assumption"])
    else:
        raise CoordinatorError(f"discovery: unknown action {kind}")


def plan(result, rules):
    """The studies and calculations of the project, each after the ones it depends on: those the rules require, those of
    every core discipline, and everything they depend on."""
    wanted = [*result.studies, *(i for i, x in rules.studies.items() if result.state(x["discipline"]) == "core")]
    ordered, visiting = [], set()

    def visit(ident):
        if ident in ordered:
            return
        if ident in visiting:
            raise CoordinatorError(f"discovery: study {ident} depends on itself")
        if ident not in rules.studies:
            raise CoordinatorError(f"discovery: unknown study {ident}")
        visiting.add(ident)
        for dependency in rules.studies[ident].get("depends_on", []):
            visit(dependency)
        visiting.discard(ident)
        ordered.append(ident)

    for ident in wanted:
        visit(ident)
    return ordered


def chains(studies, rules):
    """The longest dependency paths of a plan: each starts with a study that depends on none and ends with one nothing
    in the plan depends on."""
    needed_by = {i: [j for j in studies if i in rules.studies[j].get("depends_on", [])] for i in studies}

    def walk(ident):
        after = needed_by[ident]
        return [[ident]] if not after else [[ident, *rest] for nxt in after for rest in walk(nxt)]

    starts = [i for i in studies if not rules.studies[i].get("depends_on")]
    return [path for start in starts for path in walk(start) if len(path) > 1]


def input_findings(inputs):
    """Findings on the documents handed over: unreadable or announced but not delivered."""
    found = set()
    for item in inputs:
        if item.get("readable") is False:
            found.add("unreadable_input")
        if item.get("delivered") is False:
            found.add("missing_document")
    return found


FACTS_FILE = Path("discovery") / "facts.json"
WORDS = {
    "es": {"class": "Clasificación", "none": "sin clasificar", "disciplines": "Disciplinas", "blocking": "Datos que bloquean",
           "refinable": "Datos a refinar", "gates": "Compuertas", "plan": "Estudios y cálculos, en orden", "findings": "Hallazgos", "supplier": "lo aporta",
           "states": {"core": "núcleo", "conditional": "condicional", "limited": "limitada", "interface_only": "solo interfaz",
                      "not_applicable": "no aplica", "excluded": "excluida"}},
    "en": {"class": "Classification", "none": "not classified", "disciplines": "Disciplines", "blocking": "Blocking facts",
           "refinable": "Facts to refine", "gates": "Gates", "plan": "Studies and calculations, in order", "findings": "Findings", "supplier": "supplied by",
           "states": {s: s.replace("_", " ") for s in STRENGTH}},
}


def facts_of(path):
    """The facts of a project folder (``discovery/facts.json``) or of a facts file: a list, or ``{"facts": [...]}``."""
    path = Path(path)
    file = path / FACTS_FILE if path.is_dir() else path
    if not file.is_file():
        raise CoordinatorError(f"no facts: write them in {file}")
    data = read_json(file)
    return data if isinstance(data, list) else data["facts"], ([] if isinstance(data, list) else data.get("inputs", []))


def report(rows, inputs, rules, language="es"):
    """The discovery of a project as text lines in ``language``."""
    w, facts = WORDS[language], Facts(rows)
    result = evaluate(facts, rules)
    lines = [f"{w['class']}: {result.label or w['none']}", "", f"{w['disciplines']}:"]
    lines += [f"  {rules.name(d, language)}: {w['states'][s]}" for d, s in sorted(result.disciplines.items(), key=lambda x: (STRENGTH.index(x[1]), x[0]))]
    for title, blocking in ((w["blocking"], True), (w["refinable"], False)):
        missing = result.missing(facts, blocking)
        if missing:
            lines += ["", f"{title}:"]
            for key in missing:
                entry = rules.catalogue.get(key, {})
                question = entry.get("question", {}).get(language, key)
                lines.append(f"  {key}: {question} ({w['supplier']} {rules.name(entry.get('supplier', '?'), language)})")
    if result.gates:
        lines += ["", f"{w['gates']}: {', '.join(result.gates)}"]
    ordered = plan(result, rules)
    if ordered:
        lines += ["", f"{w['plan']}:"] + [f"  {i + 1}. {ident}" for i, ident in enumerate(ordered)]
    found = sorted(result.contradictions | input_findings(inputs))
    if found:
        lines += ["", f"{w['findings']}: {', '.join(found)}"]
    return lines


FORM_TYPES = {"scalar": "number"}  # kind of a catalogue fact -> question type of the form; a choice without values is a text


def questions(project, rules, language):
    """The blocking facts a project still lacks, as questions of the form; none when its discovery has not started."""
    file = Path(project) / FACTS_FILE
    if not file.is_file():
        return []
    rows, _ = facts_of(file)
    result = evaluate(Facts(rows), rules)
    asked = []
    for key in result.missing(Facts(rows), True):
        entry = rules.catalogue.get(key, {"kind": "text", "label": {}, "question": {}})
        options = rules.choices(key) if entry["kind"] == "choice" else []
        kind = "choice" if options else FORM_TYPES.get(entry["kind"], "text")
        question = {"id": key, "type": kind, "label": entry["label"].get(language, key), "help": entry["question"].get(language, "")}
        if options:
            question["options"] = [{"value": o, "label": str(o)} for o in options]
        if entry.get("unit"):
            question["unit"] = entry["unit"]
        asked.append(question)
    return asked


def record_answers(project, answers):
    """Write the answers of the form as given facts of the project; a fact already there takes the new value."""
    file = Path(project) / FACTS_FILE
    data = read_json(file) if file.is_file() else {"facts": []}
    rows = data if isinstance(data, list) else data["facts"]
    kept = [r for r in rows if r["key"] not in answers]
    kept += [{"key": key, "status": "given", "value": value} for key, value in sorted(answers.items())]
    if isinstance(data, list):
        data = kept
    else:
        data["facts"] = kept
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return sorted(answers)
