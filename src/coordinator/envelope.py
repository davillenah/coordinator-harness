"""Validation of an exchanged envelope using only the published contract (see each harness's communication contract).

The coordinator keeps its own reader on purpose: it must not depend on any harness's code.
"""
import hashlib
import json
import re

from coordinator.registry import CoordinatorError

NAME = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
SUPPORTED_MAJOR = "1"


def revision_of(outputs):
    canonical = json.dumps(sorted(outputs, key=lambda o: o["name"]), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def check(envelope):
    """Raise CoordinatorError when the envelope breaks the contract; return it otherwise."""
    version = str(envelope.get("contract_version", ""))
    if version.split(".")[0] != SUPPORTED_MAJOR:
        raise CoordinatorError(f"contract version {version!r} is not supported (major {SUPPORTED_MAJOR})")
    outputs = envelope.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        raise CoordinatorError("envelope has no outputs")
    names = [o.get("name", "") for o in outputs]
    bad = [n for n in names if not NAME.match(str(n))]
    if bad or len(set(names)) != len(names):
        raise CoordinatorError(f"invalid or duplicated output names: {bad or 'duplicates'}")
    if any(not o.get("unit") or o.get("value") is None for o in outputs):
        raise CoordinatorError("every output needs a value and a unit")
    if envelope.get("revision") and envelope["revision"] != revision_of(outputs):
        raise CoordinatorError("revision does not match the outputs: the file was changed after it was written")
    return envelope
