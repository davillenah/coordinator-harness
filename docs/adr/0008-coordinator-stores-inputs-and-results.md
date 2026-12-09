# ADR 0008: staleness of consumed results (0008A), non-destructive persistence (0008B) and central storage (0008C)
**Status.** 0008A = ACCEPTED (DIRECTIONAL), 0008B = ACCEPTED (DIRECTIONAL), 0008C = DEFERRED, 2026-12-08. Accepting this ADR does
not accept a central store. It accepts that staleness between producer and consumer is a real problem and has to be solved; the
concrete mechanism of storage is still open.

## Main problem kept
Detection of staleness between a producer and a consumer.
**Mandatory reference case (Project 01, 2026-12-08).** The photovoltaic harness publishes a new version; the 3D modeller keeps
using an earlier one; the coordinator must detect it. This case, observed in Project 01 (after rerunning PV and running
`sync`, `ask` kept reading the old build of the modeller), is the reference scenario to validate 0008A.

## 0008A: query of staleness (accepted as a direction)
Before a consumer runs, the coordinator can ask it whether its last result is still valid with respect to the data it imports.
- It reuses the information the harnesses already use to decide whether a result must be regenerated (their fingerprints and
  incremental logic). No new data model is introduced if that information already exists.
- It is a read-only query. Nothing is stored or moved.
**Observable success criterion.** Before running a consumer the coordinator can state: result current, result stale, producer
missing, or producer updated.

## 0008B: non-destructive persistence (accepted as a direction)
A local improvement of each harness: before an input is overwritten, the previous version is kept as an additional file.
It implies no migration, no central coordination and no change of any existing format.

## 0008C: central store (deferred)
Deferred, with 0007B: a central store of inputs, answers and results, and a single ownership of the data. Not a current
commitment.

## Kept
- The validation of data is the responsibility of the harness. The coordinator does not validate engineering data.
- `form-apply`, the questionnaire, the current inputs, the language model and the current structure of the projects.

## This ADR does not authorise
Moving existing data, migrating projects, removing the current persistence, modifying real projects, a central store of
inputs, answers or results, or a sole ownership of the data.
