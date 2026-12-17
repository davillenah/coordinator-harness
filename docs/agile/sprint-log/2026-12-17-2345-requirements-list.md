## 2026-12-17: the complete list of requirements of every harness (CHG-047)
`harness.py requirements` reads, from the files of every harness and without importing any code, its modules (the
question each answers, the data it requires, may use and publishes, the systems it applies to), the fields of each
input file and the handover profiles. `--write` keeps the result in `knowledge/requirements.json` and
`docs/requirements.md`: 16 harnesses, 105 modules, 2591 input fields, 322 exchanged data and one gap, `system.type`,
which the energy storage module of the photovoltaic harness requires and no module publishes.
