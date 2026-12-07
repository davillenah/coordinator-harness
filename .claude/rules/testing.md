---
paths:
  - "src/coordinator/**"
  - "tests/**"
---
# Testing

- Run `PYTHONPATH=src python -m unittest discover -s tests -t .` after every change; all tests pass before the work is done.
- Tests build their own small harnesses and projects in temporary folders: they never need a real harness or `00-projects/`.
- A form or a message shown to the user is tested in each language it exists in.
