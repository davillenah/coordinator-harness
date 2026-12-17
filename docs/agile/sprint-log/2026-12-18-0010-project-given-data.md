## 2026-12-17: data given by the project are not gaps (CHG-048)
The one gap of the list of requirements, `system.type`, required by the energy storage module of the photovoltaic
harness, was false: the pipeline of every harness takes it from the project. The list now reads, as text, the
constants each pipeline marks "given by the project" (a name or a prefix such as `installation.`), lists them under
"Given by the project" and no longer counts them as gaps. Result: 0 gaps.
