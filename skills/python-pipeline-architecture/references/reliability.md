# Reliability

## Idempotent load

| Target | Approach |
| --- | --- |
| Table partitioned by scope | Delete and insert the scope in one transaction |
| Entities with a key | Upsert (`ON CONFLICT DO UPDATE`) |
| Files or object storage | One path per scope; write to a temporary key, then rename or update a pointer |
| Warehouse | Staging table, checks, then partition swap or `MERGE` |
| External API | Idempotency key per record, or a table of sent records |

Prevent two runs of the same scope at once: advisory lock or the orchestrator's concurrency limit.

## Incremental extraction

- Keep the watermark with the loaded data, in the same transaction; advance it only after success.
- `updated_at` misses rows committed late and deletions: overlap the window and deduplicate by key, or use change data capture.
- Late data: reprocess the last N scopes in each run.

## Failures

- Retry extraction of transient errors with backoff; do not retry invalid data.
- Persist the raw input before transforming it: it allows reprocessing without asking the source again.
- Long pipelines: checkpoint between expensive steps, keyed by scope and code version.
- Store rejected records where someone can review and replay them; do not log personal data.

## Alerts

Failure, missing run, rejects above normal, volume far from the usual, and data older than agreed.
