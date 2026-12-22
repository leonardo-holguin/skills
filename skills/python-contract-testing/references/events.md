# Events

```python
def test_published_event_matches_its_schema() -> None:
    """What is sent is valid for a consumer that knows only the schema."""
    schema = json.loads((FOLDER / "events/order_placed.v1.json").read_text("utf-8"))
    event = OrderPlaced(
        event_id=UUID(int=1),
        occurred_at=datetime(2026, 1, 2, tzinfo=UTC),
        order_id=7,
        total_cents=500,
    )

    message = json.loads(event.model_dump_json())

    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    assert list(validator.iter_errors(message)) == []


def test_old_message_is_still_read() -> None:
    """Messages stored before this change may arrive after it."""
    message = (FOLDER / "examples/order_placed.v1.json").read_text("utf-8")

    event = OrderPlaced.model_validate_json(message)

    assert (event.order_id, event.total_cents) == (7, 500)


def test_unknown_field_is_ignored() -> None:
    """A producer can add fields without coordinating with this consumer."""
    message = json.loads((FOLDER / "examples/order_placed.v1.json").read_text("utf-8"))

    event = OrderPlaced.model_validate(message | {"added_later": True})

    assert event.order_id == 7
```

- Publisher and consumer in different repositories: the publisher keeps the schema; the consumer keeps a copy with its version and the examples it has received.
- `jsonschema` ignores formats without a `FormatChecker`, and dates without the `format-nongpl` extra.
- Check the bytes that are really sent: build the message with the same function that publishes it, envelope included.
- Queues keep messages: during a deployment the new code reads old messages, and the old code reads new ones. Both must work.

## Order of a change

| Change | Deploy first |
| --- | --- |
| New optional field | Either |
| New field that consumers will require | Publisher; consumers when old messages are gone |
| Remove a field | Consumers stop using it; then the publisher |
| Incompatible | Publisher sends `v1` and `v2`; consumers move; `v1` is withdrawn |

- Avro or Protobuf with a schema registry already in the project: use the registry's compatibility check instead of `check_breaking.py`.
