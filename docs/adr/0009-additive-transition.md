# ADR 0009: additive transition, nothing removed
**Status.** ACCEPTED (DIRECTIONAL), 2026-12-08. It authorises no code, no new contract, no migration, no change of data and no
change of existing projects.

**Decision.**
- Every new capability is additive. There is no cut-over day. Backward compatibility is mandatory.
- The existing commands, suites and golden files stay.
- Rollout is progressive and versions coexist: a change may reach some repositories before others. The coordinator keeps the
  current mechanism as a fallback while any harness lacks the new one. Partial compatibility between repositories is allowed.
- The state of a harness is derived from observable behaviour (for example: it answers `capabilities`, or it does not). No
  manual register of states is kept. There is no explicit `legacy` or `hub-ready` classification, no dependency on `run-job`
  and no `orchestration: "hub"` mark: without an authorised implementation those categories add nothing.

**Golden files.** The transition does not forbid regenerating them when an engineering correction legitimately changes them
(rule 8). It forbids regenerating them only to fit the migration.

**Evidence.** G1 executed, G3 executed (synthetic projects), path and write audits. Executed, skipped and not verifiable are
always reported apart. G2 is never declared green without being executed.

**Rollout protocol for any later change.** First pv-harness and modeler3d-harness, then the template of the 14 module
harnesses; every repository runs its own suite; the report is made per repository.

**Main acceptance criterion.** A fictitious harness can be added through the registry and its `capabilities` alone, without
changing any specific logic of the coordinator.

**Legacy commands.** This ADR does not retire any command. Retiring one is a separate decision of the user.

**Acceptance does not imply:** code, new contracts, migrations, changes of data or changes of existing projects.
