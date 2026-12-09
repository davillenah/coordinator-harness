# ADR 0005: disciplines communicate only through published data names
**Status.** ACCEPTED (DIRECTIONAL), 2026-12-08. Accepted as an architectural direction. It does not authorise the
implementation of a catalog, a graph or a scheduler, and it does not open work automatically.

**Decision.**
- Harnesses communicate through data names, never through discipline names.
- `consumes` and `produces` are lists of dotted data names (for example `array.tilt`, `layout.placements`). They state a
  dependency of data, not a dependency between disciplines. Nobody names a producer or a consumer.
- Names are neutral towards their producer: a new name does not carry a discipline, a method, a tool or a stage in its first
  segment.
- `consumes` and `produces` are derived from artefacts the harness already has (manifests `requires`, `optional` and
  `publishes`, and the other declarations of its kits) whenever that is possible. No list is kept twice by hand.

**The catalog.** It stores only: the name of the datum, its valid aliases, its producer(s) and its consumer(s). It stores no
unit, no meaning, no validation rule and no domain knowledge. The meaning of a datum stays in the harness that publishes it.

**Names.** Existing names are not renamed. A later change of naming is made with aliases. Backward compatibility is mandatory.

**Compatible with the current mechanisms.** Handover profiles named after a consumer (for example `cad-bim`) stay valid and
compatible; this ADR does not oblige to remove them. While `from_discipline` exists, an ambiguity is resolved with the
information that already exists (the discipline asked). This ADR complements the current mechanisms and removes none.

**Observable success criterion.** Before a harness runs, the coordinator can detect: data consumed with no producer, data
produced with no consumer and ambiguous dependencies. Reference case: `structure.posts`, required by the 3D modeller and
published by nobody, is detected before the run.

**Minimum implementation accepted (variant B).** `consumes`, `produces` and a check of their consistency. It does not
require a global graph, an automatic plan, an automatic resolution or a scheduler.

**Acceptance does not imply:** a catalog implementation beyond the names above, a graph, a scheduler, a change of contract
(that is ADR 0007), a change of the place of data (ADR 0006), a renaming or any change of observable behaviour.

**Consequence.** `link {from, to}`, `route SOURCE TARGET` and `requests.from_discipline` stay working. Handover profiles stay.
Adding harness number 101 needs a registry entry and its declarations.
