# Testing

Run everything: `PYTHONPATH=src python -m unittest discover -s tests -t .` (standard library only).

| Kind | File | Proves |
|---|---|---|
| Unit | `tests/test_coordinator.py` | envelopes, registry, routing, questions, projects, forms, shared folder |
| Governance | `tests/test_governance.py` | ignored paths, agile identifiers, agent definitions |

## Private project data
`00-projects/` is not versioned. Tests never need it or a real harness: they build their own small ones in temporary folders.

## Not covered
- The JavaScript of the forms is not executed by the tests: the generated pages are checked as data.
