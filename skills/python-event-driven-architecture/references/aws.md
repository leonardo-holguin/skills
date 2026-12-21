# AWS

## Choose

| Need | Service |
| --- | --- |
| Several consumers of the same event (default) | SNS topic → one SQS queue per consumer |
| Routing by content, AWS or SaaS events, schedules | EventBridge → SQS per consumer |
| Work for a single consumer | SQS |
| Order per key | FIFO topic and queue, `MessageGroupId` = entity id |
| Replayable stream, high volume | Kinesis or MSK |
| Multi-step process with state | Step Functions |

Put an SQS queue between the broker and every consumer: it absorbs load and holds failures.

| Consumer | When |
| --- | --- |
| Lambda | Short, irregular load |
| ECS worker | Long or constant work, heavy dependencies, many database connections |

## Publisher and worker

```python
class SnsPublisher:
    def __init__(self, client: Any, topic_arn: str) -> None:
        self._client = client
        self._topic_arn = topic_arn

    def publish(self, envelope: Envelope) -> None:
        self._client.publish(
            TopicArn=self._topic_arn,
            Message=envelope.model_dump_json(),
            MessageAttributes={  # Lets each subscription filter by type
                "type": {"DataType": "String", "StringValue": envelope.type}
            },
        )


def poll_once(
    client: Any, queue_url: str, consume: Callable[[str], None], *, wait: int = 20
) -> None:
    response = client.receive_message(
        QueueUrl=queue_url, MaxNumberOfMessages=10, WaitTimeSeconds=wait
    )
    for message in response.get("Messages", []):
        try:
            consume(message["Body"])
        except Exception:
            # Not deleted: SQS redelivers it, then moves it to the DLQ
            logger.exception("Event failed", extra={"message_id": message["MessageId"]})
            continue
        client.delete_message(
            QueueUrl=queue_url, ReceiptHandle=message["ReceiptHandle"]
        )
```

- Create one client per process and set `botocore` timeouts; use `types-boto3[sns,sqs]` instead of `Any`.
- Worker process: call `poll_once` in a loop, stop on `SIGTERM` after the current batch.
- Messages of a batch are processed one after another: the visibility timeout must cover the whole batch.

## Lambda consumer

```python
processor = BatchProcessor(event_type=EventType.SQS)


@cache
def session_factory() -> sessionmaker[Session]:
    return sessionmaker(create_engine(os.environ["DATABASE_URL"], pool_size=1))


def handle_record(record: SQSRecord) -> None:
    consume(session_factory(), record.body)


def handler(event: dict[str, Any], context: Any) -> Any:
    return process_partial_response(
        event=event, record_handler=handle_record, processor=processor, context=context
    )
```

- Requires `aws-lambda-powertools`. Return partial failures **and** enable `ReportBatchItemFailures` on the event source mapping; without it, failed records are deleted as successful.
- FIFO queue: use `SqsFifoPartialProcessor`, which stops at the first failure to keep order.
- Create engine and clients once per environment, outside the record handler.
- Relational database: limit concurrency (`maximum_concurrency`) or use RDS Proxy.
- FastAPI is not needed for consumers.

## Infrastructure settings

Define in the project's IaC tool (Terraform, CDK, SAM); code receives URLs and ARNs through environment variables.

| Setting | Value |
| --- | --- |
| SNS subscription | `raw_message_delivery = true`; filter policy by `type` |
| Queue policy | Only the topic may send (`aws:SourceArn`) |
| Visibility timeout | ECS: above the maximum batch time. Lambda: at least 6 times the function timeout |
| Redrive policy | DLQ with `maxReceiveCount` around 5 |
| DLQ retention | Maximum; longer than the source queue |
| Alarms | DLQ not empty; age of oldest message |
| Encryption and IAM | Encrypted queues; each role limited to its own topic or queue |

The relay runs as a scheduled Lambda or a small ECS service with access to the database.
