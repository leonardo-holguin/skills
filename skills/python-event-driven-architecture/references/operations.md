# Operations

## Watch

| Signal | Meaning |
| --- | --- |
| DLQ not empty | Failure that needs a person |
| Age of the oldest message | Consumer slower than the producer, or stopped |
| Age of the oldest pending outbox row | Relay stopped or broker rejecting |
| Handler errors and duration by event type | Regressions |

Log `event_id`, `type`, `correlation_id` and `consumer` for each message; not the payload.

## Replay from the DLQ

1. Read a sample and find the cause.
2. Fix and deploy.
3. Redrive to the original queue at a limited rate; idempotency makes repeats safe.
4. Discard only with a decision recorded, and never by purging without reading.

## Deploy

- Consumers first, producers after, for every contract change.
- On shutdown: stop receiving, finish or release current messages, exit.
- New consumers that need history: load it from the source or an archive; topics do not keep past events, except streams.

## Documentation

Keep one table in the repository: event, version, producer, consumers, meaning. AsyncAPI if several teams share contracts.
