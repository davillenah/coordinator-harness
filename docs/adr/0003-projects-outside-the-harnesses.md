# ADR 0003: projects live outside the harnesses
**Decision.** Projects, real or fictitious, are in `00-projects/<id>/<language>/<discipline>`, with what is common to the
project once in `.project/`. A harness keeps only its own `simulations/`.
**Consequence.** Disciplines interact on one project; the harness repositories hold no project data.
