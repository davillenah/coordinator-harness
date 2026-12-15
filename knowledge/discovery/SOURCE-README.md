# `config/discovery`

Status: **in development**

The data of Engineering Discovery (ADR-0045, drafts 0045 to 0051): the schemas of the data model, the vocabulary, the fact catalogue, the thresholds, the rule base, the study catalogue, the deliverables catalogue and the scenario library that is the oracle of the future reasoning function. **No production code reads these files yet.** They are checked only by `harness/tests/unit/test_discovery_assets.py`; the reasoning function and the engine package come with DSC-06 and DSC-09, and these files move there (or are read through the platform) without change of content.

Everything here is **Research-Derived, Pending Verification**: proposed from the validation exercises of 2026-11-30, every `review.status` is `pending_review`, and only a person approves. A threshold has no value until the owner supplies it (`value_status: owner_pending`); the engine fails loudly and never defaults. Every user-visible text carries English and Spanish.

| File | What it is | Work item |
|---|---|---|
| `schema/*.schema.json` | JSON Schema 2020-12 of every file below, of a fact row, of the result of the reasoning function and of a scenario | DSC-01 |
| `vocabulary.json` | disciplines, suppliers, statuses, kinds, phases | DSC-01 |
| `fact_catalogue.json` | 106 fact keys with owner, supplier, minimum status, users, question in both languages (seeded from `docs/governance/phase_0/FACT_CATALOGUE_DRAFT.md`) | DSC-02 |
| `thresholds.json` | the thresholds the rules refer to, all `owner_pending` | DSC-03 |
| `rules.json` | the rule base v1: classification, activation, exclusion, contradictions, missing facts, studies, gates, assumptions | DSC-03 |
| `studies.json` | studies (answer a question) and calculations (produce traceable numbers), with the facts each needs and gives and their dependencies | DSC-04 |
| `deliverables.json` | the deliverables with class, phase, folder of the 12-folder layout and producer | DSC-05 |
| `scenarios/sc_01.json` to `sc_06.json` | the six scenarios with their expected results, to be confirmed by the owner (OD-20) | DSC-15 (asset) |

Rules of the data:
1. One owner discipline per fact key; an external source has an internal custodian.
2. A rule condition never carries a number: it compares with a threshold by id.
3. A discipline that no rule activates is excluded with the reason "no fact calls for it" (a default of the reasoning function).
4. Study and calculation stay separate; a study quotes numbers by the id of the calculation that gives them.
5. No client, site or maker name appears in any file; the scenarios are generic.
6. (Draft semantics, pending review, PVW-22 and PVW-24.) When several rules set the state of one discipline, the strongest wins: core, conditional, limited, interface only, not applicable, excluded. A fact with more than one active value is conflicted and blocks like a missing fact. A threshold with no value fails loudly only when the fact it tests is present.
7. A scenario may carry `threshold_fixtures`: values for owner-pending thresholds used only to evaluate that scenario. They are not the owner's values and never feed an engine.
