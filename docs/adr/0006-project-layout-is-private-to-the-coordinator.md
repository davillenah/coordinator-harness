# ADR 0006: a harness does not depend on the physical structure of the project
**Status.** ACCEPTED (DIRECTIONAL), 2026-12-08. Accepted as an architectural direction. It authorises no migration, no change
of layout, no change of persistence and no change on existing projects.

**Decision (principles kept).**
- A harness does not depend on knowing the physical structure of another harness.
- A harness does not depend on relative paths between disciplines.
- A harness can receive explicit context from outside.

**Stays in force (this ADR revokes none of it).**
- The current decision on `.pvharness` and `.modeler3d`.
- The current layout of projects (`00-projects/<id>/<language>/<discipline>`).
- Compatibility with existing projects.
- The existing commands.

**Not a current commitment (subject to later ADRs and to an explicit decision about existing projects).** That the coordinator
writes `project.json`, that the coordinator is the sole owner of the inputs and that the hidden folders become a private
cache.

**Out of this ADR.** The representation of the inputs and the publication of artefacts (memos, figures, models, simulations
and deliverables) are resolved in later ADRs.

**Observable success criterion.** A new harness can be integrated without depending on relative paths of the kind
`../exchange/...` and without depending on the physical names of sibling folders.

**Preferred way.**
- Alternative B: additive explicit parameters (the harness accepts locations and context given by whoever calls it, as it
  already does with `export --out` and the simulations folder variable); existing commands stay.
- Alternative D: new harnesses are born with the new model.
- Alternative C (the whole model for every harness at once) is not approved as an implementation plan.

**Acceptance does not imply:** moving folders, migrating projects, removing hidden folders, changing persistence or changing
the effective ownership of the data. ADR 0003 is amended only when a concrete implementation is approved.
