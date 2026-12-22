# Event Design

## Contract

```python
class OrderPlaced(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")
    type: Literal["order.placed"] = "order.placed"

    order_id: int
    total_cents: int

    def to_envelope(self, correlation_id: str) -> Envelope:
        data = self.model_dump(mode="json", exclude={"type"})
        return Envelope(type=self.type, correlation_id=correlation_id, data=data)
```

- `extra="ignore"` lets producers add fields first.
- Money in integer minor units, times in UTC with offset, ids as opaque values.
- No secrets, and no personal data that consumers do not need: events are copied and retained.
- Large content (files, documents): store it and send its location.

## How much data

| Style | Content | Use when |
| --- | --- | --- |
| Fact with data (default) | Ids and values that consumers need | Most cases |
| Notification | Ids only | Data is sensitive or must be read fresh; accept calls back to the producer |
| Full state | Entity snapshot and version | Consumers keep a local copy |

## Command or event

- Event: the producer does not care who reacts. Published to a topic.
- Command: one known receiver must act (`invoice.generate`). Sent to that receiver's queue; imperative name.

## Versioning

- Compatible: add an optional field. Same version.
- Incompatible: remove, rename, change type or meaning. New version.
- Steps: consumers support both versions; producer publishes both or switches; remove the old one when its queues and DLQs are empty.
- Keep a sample JSON per published version and test that current models still parse it.

## Correlation

- `correlation_id` starts at the entry point (request id) and is copied to every event caused by it.
- Bind it to the logging context in each consumer.
