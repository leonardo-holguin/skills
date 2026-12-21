---
name: python-event-driven-architecture
description: Event-driven architecture for Python services - event contracts, transactional outbox, idempotent consumers, retries and dead-letter queues, ordering, sagas, with AWS examples (SNS, SQS, EventBridge, Lambda) and broker-neutral rules. Use before answering questions about duplicated, lost or out-of-order messages in a queue consumer, and when services communicate through a broker, when publishing or consuming events, processing queues with workers or Lambda, or fixing lost, duplicated or out-of-order messages.
license: MIT
metadata:
  scope: architecture
  architecture: event-driven
  python: ">=3.12"
---

# Python Event-Driven Architecture

Components announce facts through a broker, and no event is lost, applied twice or silently ignored.

## When Not to Use

Say so and propose the simpler option before applying it:

| Situation | Simpler option |
| --- | --- |
| Caller needs the result now | Direct call |
| Slow work after a response (email, report) | One queue and one worker; use only the consumer rules below |
| All parts live in one process | In-process events |
| One consumer and no plan for others | Direct call or one queue |

If the user still wants it, proceed.

## Structure

```
src/<package>/
├── events.py         # Event contracts, published and consumed
├── messaging.py      # Envelope, outbox, idempotent consumer
├── <business code>   # Unaware of the broker
├── aws.py            # Broker adapter: publisher, polling
└── entrypoints/      # api.py, relay.py, worker.py, lambda_handler.py
```

This covers how components communicate. Organize the business code by its own complexity.

## Rules

### Events

- An event is a past fact named by the business: `order.placed`, not `send_email` or `order_row_updated`.
- Common envelope: `id`, `type`, `version`, `occurred_at`, `correlation_id`, `data`.
- Contracts are explicit Pydantic models, never serialized ORM rows.
- Only additive changes within a version. Consumers ignore unknown fields.
- Design and versioning: [references/event-design.md](references/event-design.md).

### Publishing

- Never commit and then publish directly: a crash in between loses the event. Store it in an outbox within the business transaction; a relay publishes it.
- Direct publishing is acceptable only if losing the event has no consequence; say so in a comment.

### Consuming

- Delivery is at least once. Record the event id and its effect in the same transaction.
- Acknowledge after commit, never before.
- External effects cannot join the transaction: pass the event id as idempotency key.
- One queue per consumer; never share a queue between different consumers.
- Failed messages are redelivered a limited number of times, then go to a dead-letter queue (DLQ) with an alarm.
- Never catch, log and acknowledge an unexpected error.
- Unknown type or version in the queue: fail, so that it reaches the DLQ. Filter unwanted types at the subscription.
- Do not call back the producer for each message; carry the needed data in the event.
- Outbox, idempotency, retries: [references/reliability.md](references/reliability.md).

### Ordering

- Do not assume order. If needed, only per key (`order_id`), never global.
- Prefer making order irrelevant: carry an entity version and ignore older ones.

### Processes with several steps

- Two or three steps: choreography. More, or with compensations: an explicit orchestrator with stored state. See [references/workflows.md](references/workflows.md).

## Broker

- Use the project's broker. On AWS with none chosen: SNS → SQS per consumer.
- Services and code: [references/aws.md](references/aws.md). Other brokers: [references/brokers.md](references/brokers.md).
- Broker SDK types stay in the adapter and entry points.

## Workflow

### New project

1. List events, producers and consumers with the user; confirm that each flow needs events.
2. Copy [assets/messaging.py](assets/messaging.py), point `Base` to the project's and create migrations for both tables. Requires SQLAlchemy and Pydantic.
3. Build one flow end to end, including DLQ and alarm, before adding more.

### Add an event

1. Contract in `events.py`; `add_to_outbox` inside the existing transaction.
2. Consumer with `handle_once`; its queue, filter, DLQ and alarm.
3. Tests: published with the change, duplicate ignored, failure retried. See [references/testing.md](references/testing.md).
4. Document producer, consumers and schema.

### Review

Report with `file:line`, in this order: publish outside the outbox; acknowledge before commit; non-idempotent handlers; swallowed errors; missing DLQ or alarm; breaking contract changes; assumed order; events that are disguised commands.

Monitoring, replay and incidents: [references/operations.md](references/operations.md).
