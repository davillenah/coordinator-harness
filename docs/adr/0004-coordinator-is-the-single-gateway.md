# ADR 0004: the coordinator is the single gateway between harnesses
**Status.** ACCEPTED (DIRECTIONAL), 2026-12-08. Accepted as an architectural direction. It does not authorise any implementation
by itself and it does not open work automatically.

**Decision.**
- The coordinator is the only gateway between harnesses.
- A harness does not know another harness.
- A harness does not know how the coordinator works inside.
- The coordinator holds no engineering logic: it transports, validates and reports.

**Not stated as current fact (potential objectives, decided apart).** That the coordinator is the only reader of the
project, that it is the only writer of the project and that no harness owns the project. Today each harness owns its own
folder and is reached through its command line. These three statements are objectives that ADR 0006 (layout) and ADR 0008
(storage) may take up, each decided on its own and with the authorisation of the user for every project.

**Responsibilities this ADR does not hold.** Versioning of results, planning of runs, detection of stale results and central
storage of results are not decisions of this ADR. They belong to the ADR that implements them (ADR 0008, with ADR 0007 for the
job and result formats).

**Observable success criterion.** The coordinator can detect, and report, when a result consumed by a harness is out of
date with respect to the last publication of its producer.
Reference case: photovoltaic publishes new results; the 3D modeller still shows a model built from an earlier publication;
the coordinator detects it and says so.

**Acceptance does not imply:** a change of the place of data, a migration of projects, a change of contract, a change of
observable behaviour, an implementation of the catalog, of `consumes`/`produces` or of `run-job`.

**Consequence.** Builds on ADR 0001. A harness stays a black box towards the other harnesses. Any later transition is additive
(ADR 0009): current commands, tests and golden files stay.
