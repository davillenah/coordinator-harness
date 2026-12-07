# ADR 0001: harnesses are independent
**Decision.** No harness imports another or the coordinator. Each runs, tests and is versioned alone.
**Consequence.** The coordinator talks to a harness only through its command line and the communication contract.
