# Coding standards (people and agents)

## Language
Code, comments, documentation and tests in English. Wording shown to the user (forms) is one language per file.

## Clean code
- Names say intent. Small functions with one reason to change.
- No global mutable state. Immutable dataclasses for records.
- Comments explain why, not what. Every source file has a docstring.
- Errors are `CoordinatorError` with a message that names the path or value at fault.

## Dependencies
Standard library only. A new third-party dependency needs an ADR.

## Boundaries
- Never import harness code; never write inside a harness folder; talk through its command line and the contract.
- No project data in code, tests or documents. Project data lives in `00-projects/`.

## Definition of done
See `docs/agile/DEFINITION_OF_DONE.md`.
