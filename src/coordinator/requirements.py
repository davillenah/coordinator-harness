"""The complete list of requirements of every harness, read from its files: no harness code is ever imported.

For every harness and every module: the engineering question it answers, the data it requires from other modules or
harnesses, the data it may use when present, the data it publishes, the system types it applies to, and the fields of
its input file (`schemas/inputs/<module>.schema.json`). Across harnesses: who publishes and who needs each datum, and
the gaps, data some module requires that no module, no handover profile and no project publishes. Handover profiles
say what a harness hands to each consumer. Data given by the project (the system type, the installation) are declared in
the pipeline of each harness as a constant with the comment "given by the project" (`SYSTEM_TYPE = "system.type"`); a
value ending in a dot gives every datum under it (`"installation."`). They are read as text, as the contract version.

    collect(registry)        -> {"harnesses": {...}, "data": {...}, "gaps": [...]}
    markdown(catalogue)      -> the same as a readable list
"""
import json
import re

MANIFESTS = "src/*/modules/*/manifest.json"
PIPELINES = "src/*/core/pipeline.py"
GIVEN = re.compile(r'^\w+\s*=\s*"([^"]+)"\s*#[^\n]*given by the project', re.MULTILINE)
MAX_DEPTH = 4


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fields(schema, prefix="", depth=0):
    """Every field of an input schema as `path: type`, arrays marked with `[]`, down to MAX_DEPTH levels."""
    found = {}
    for name, spec in (schema.get("properties") or {}).items():
        path = f"{prefix}.{name}" if prefix else name
        kind = spec.get("type", "any")
        if kind == "array" and isinstance(spec.get("items"), dict) and depth < MAX_DEPTH:
            found[path + "[]"] = spec["items"].get("type", "any")
            found.update(fields(spec["items"], path + "[]", depth + 1))
        elif kind == "object" and depth < MAX_DEPTH and spec.get("properties"):
            found[path] = "object"
            found.update(fields(spec, path, depth + 1))
        else:
            found[path] = kind if isinstance(kind, str) else "/".join(kind)
    return found


def _module(harness, manifest_path):
    m = _read(manifest_path)
    schema = harness.directory / "schemas" / "inputs" / f"{m['id']}.schema.json"
    return {"id": m["id"], "title": m.get("title", ""), "question": m.get("question", ""),
            "requires": list(m.get("requires", [])), "optional": list(m.get("optional", [])),
            "publishes": list(m.get("publishes", [])), "systems": list(m.get("systems", [])),
            "inputs": fields(_read(schema)) if schema.is_file() else {}}


def project_given(harness):
    """The data its pipeline takes from the project, as declared in its source: names, or prefixes ending in a dot."""
    found = {name for p in harness.directory.glob(PIPELINES) for name in GIVEN.findall(p.read_text(encoding="utf-8"))}
    return sorted(found)


def _given(key, names):
    return any(key == n or (n.endswith(".") and key.startswith(n)) for n in names)


def harness_requirements(harness):
    """The modules, handover profiles and data given by the project of one harness, from its files."""
    modules = [_module(harness, p) for p in sorted(harness.directory.glob(MANIFESTS))]
    return {"discipline": harness.discipline, "present": harness.exists, "modules": modules,
            "handoffs": harness.catalog() if harness.exists else {}, "project_given": project_given(harness)}


def _index(harnesses):
    data = {}

    def entry(key):
        return data.setdefault(key, {"published_by": [], "required_by": [], "optional_for": [], "handed_to": [],
                                     "given_by_project": []})

    for hid, h in harnesses.items():
        for m in h["modules"]:
            where = f"{hid}/{m['id']}"
            for key in m["publishes"]:
                entry(key)["published_by"].append(where)
            for key in m["requires"]:
                entry(key)["required_by"].append(where)
                if _given(key, h["project_given"]) and hid not in entry(key)["given_by_project"]:
                    entry(key)["given_by_project"].append(hid)
            for key in m["optional"]:
                entry(key)["optional_for"].append(where)
        for consumer, outputs in h["handoffs"].items():
            for key in outputs:
                entry(key)["handed_to"].append(f"{hid} -> {consumer}")
    return dict(sorted(data.items()))


def collect(registry):
    """Every requirement of every registered harness, who meets it, and what nobody meets."""
    harnesses = {h.id: harness_requirements(h) for h in registry.all()}
    data = _index(harnesses)
    gaps = [key for key, d in data.items()
            if d["required_by"] and not (d["published_by"] or d["handed_to"] or d["given_by_project"])]
    totals = {"harnesses": len(harnesses), "modules": sum(len(h["modules"]) for h in harnesses.values()),
              "inputs": sum(len(m["inputs"]) for h in harnesses.values() for m in h["modules"]),
              "data": len(data), "gaps": len(gaps)}
    return {"note": "Generated by `harness.py requirements --write` from the files of every harness; do not edit.",
            "totals": totals, "harnesses": harnesses, "data": data, "gaps": gaps}


def _module_lines(m):
    lines = [f"- **{m['id']}**: {m['title']}"]
    if m["question"]:
        lines.append(f"  - question: {m['question']}")
    for label in ("requires", "optional", "publishes", "systems"):
        if m[label]:
            lines.append(f"  - {label}: {', '.join(m[label])}")
    if m["inputs"]:
        lines.append(f"  - inputs ({len(m['inputs'])}): " + ", ".join(f"`{k}`" for k in m["inputs"]))
    return lines


def markdown(catalogue):
    """The catalogue as a readable list: totals, gaps, then every harness and module."""
    t = catalogue["totals"]
    lines = ["# Requirements of every harness", "", catalogue["note"], "",
             f"{t['harnesses']} harnesses, {t['modules']} modules, {t['inputs']} input fields, {t['data']} exchanged data, "
             f"{t['gaps']} gaps.", "", "## Gaps: required, and published by no module, no handover and no project", ""]
    for key in catalogue["gaps"]:
        lines.append(f"- `{key}`: required by {', '.join(catalogue['data'][key]['required_by'])}")
    if not catalogue["gaps"]:
        lines.append("- none")
    given = {k: d["given_by_project"] for k, d in catalogue["data"].items() if d["given_by_project"]}
    lines += ["", "## Given by the project", ""]
    lines += [f"- `{k}`: for {', '.join(hids)}" for k, hids in given.items()] or ["- none"]
    for hid, h in catalogue["harnesses"].items():
        lines += ["", f"## {hid} ({h['discipline']})", ""]
        lines += [line for m in h["modules"] for line in _module_lines(m)] or ["- no modules found"]
        for consumer, outputs in h["handoffs"].items():
            lines.append(f"- handover to **{consumer}**: {', '.join(outputs)}")
    return "\n".join(lines) + "\n"
