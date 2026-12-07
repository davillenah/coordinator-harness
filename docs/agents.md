# Agents

Definitions in `.claude/agents/`, usable by Claude Code when it is opened in `coordinator-harness`.

| Team | Agent | Role | Can write |
|---|---|---|---|
| platform | `developer` | code, tests, documentation | yes |
| platform | `auditor` | independent review | no |
| platform | `verifier` | runs tests, the structure check and the privacy check | no |

Rules for all of them: `CLAUDE.md`. They are started only on demand.

The coordinator has no discipline experts, no council and no study agents: engineering belongs to each harness. The main
session coordinates through the `sprint-loop` skill. Skills: `audit-docs`, `log-finding`, `sprint-loop`.
