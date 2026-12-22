# Multi-step Workflows

| | Choreography | Orchestration |
| --- | --- | --- |
| Control | Each service reacts to events | One component decides the next step |
| Use when | 2-3 steps, few failures to undo | More steps, compensations, deadlines |
| Risk | Nobody sees the whole flow | Orchestrator accumulates business rules |

## Orchestrator

- Store the state per process (`order_id`, step, deadline) in the database; never in memory.
- Each transition: consume a reply, update the state and add the next command to the outbox, in one transaction.
- Every step has a deadline and a defined failure path.
- Existing options before writing one: Step Functions on AWS, Temporal elsewhere.

## Compensation

- There is no distributed rollback: each completed step has a business action that offsets it (refund, release stock).
- Compensations are idempotent and can be retried.
- Place steps that cannot be undone last.
- If a compensation fails repeatedly, alert a person; do not discard it.

Expose intermediate states (`pending_payment`) to users instead of hiding eventual consistency.
