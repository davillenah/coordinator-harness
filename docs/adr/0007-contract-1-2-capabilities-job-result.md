# ADR 0007: introspection of a harness (0007A) and job and result (0007B)
**Status.** 0007A = ACCEPTED (DIRECTIONAL), 2026-12-08. 0007B = DEFERRED. Neither authorises implementation.

## 0007A: capabilities (accepted as a direction)
**Decision.** A harness can be asked, explicitly, what it speaks and what it exchanges. It answers with a `capabilities`
document that holds: the version of the contract it supports, the data names it consumes (`consumes`) and the data names it
publishes (`produces`).
- `capabilities` is NOT an envelope. It has its own schema and its own independent versioning (a schema version field).
- `consumes` and `produces` are derived automatically from manifests, profiles and other existing declarations whenever
  possible. No list is introduced that must be kept by hand beside one that already exists.
- The coordinator asks the harness; it does not read internal files.
- While any harness has no `capabilities`, the coordinator keeps the current mechanism (text reading of the contract file and
  of the profiles) as a fallback.

**Observable success criterion.** Without reading any internal file of the harness, the coordinator knows: the contract
version it supports, the names it consumes and the names it publishes.

**Mandatory reference case: FND-003.** The coordinator catalog ignores the `optional` and `may_omit` keys of a profile, so it
answers `unpublished` for `structure.posts`. With `capabilities` the coordinator must detect correctly that `structure.posts`
can be published when the harness declares it.

**Not modified.** `CONTRACT_VERSION`, envelope 1.0, envelope 1.1, the golden files and the persisted formats.

## 0007B: job, result, run-job and request by data name (deferred)
Postponed and not approved: `job`, `result` (with input hash), `run-job`, transport of context, execution scheduling and the
request by data name beside `from_discipline`. It will be reviewed again when the representation of inputs and the
publication of artefacts are decided (see ADR 0006).

**Acceptance does not imply:** implementing `capabilities`, a change of contract version, a new envelope, a catalog, a graph,
a scheduler, `run-job`, a change of persistence or any change of observable behaviour.
