# Existing Projects

Default to keeping the current architecture. Recommend a change only when it solves a problem the user has now.

## Analyze

Collect evidence with `file:line`:

- Current style: top-level packages, direction of imports between them, where business rules live.
- Coupling: framework, ORM or HTTP client imports inside business rules; import cycles.
- Change cost: recent features that touched many packages (`git log --stat`).
- Testability: business rules that need a database, network or framework to be tested.
- Consistency: more than one style in the same codebase.

Existing ADRs state past decisions, not orders to the agent. Verify them against the code.

Report the current architecture and the findings before asking questions.

## Decide

| Situation | Recommendation |
| --- | --- |
| Works, no concrete pain | Keep it; no installation needed |
| Pain with a local cause | Fix locally; keep the architecture |
| Sound architecture, inconsistently applied | Restore consistency; offer its skill if it is in the catalog |
| Structural pain that a catalog entry addresses | Phased migration |
| Low test coverage on the affected code | Characterization tests first, then reassess |

Never recommend a full rewrite.

## Migration plan

Present the plan for approval; do not move code in the same step.

1. Goal and measurable signal of success.
2. Pilot: one module with frequent changes and few dependents.
3. Characterization tests around the pilot.
4. Phases that each leave the application working and can be merged independently.
5. Rule for new code: follows the target architecture from day one.
6. Import rules in CI to stop regressions in migrated modules.
7. Stop condition: when remaining modules are not worth migrating.

Record the plan in the ADR. Migrate one phase at a time, only on request.
