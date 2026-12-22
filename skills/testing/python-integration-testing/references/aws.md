# AWS: SNS, SQS and S3

The `aws` fixture uses the `moto` server in a container: no account and no cost. LocalStack is also valid, but it requires an account and a token, in CI too; use it only if the project already does.

## Event through SNS and SQS

```python
def test_event_reaches_the_queue(aws: boto3.Session, aws_url: str) -> None:
    """BR-08: a placed order arrives at the billing queue."""
    sns = aws.client("sns", endpoint_url=aws_url)
    sqs = aws.client("sqs", endpoint_url=aws_url)
    topic = sns.create_topic(Name="orders")["TopicArn"]
    queue = sqs.create_queue(QueueName="billing")["QueueUrl"]
    attributes = sqs.get_queue_attributes(QueueUrl=queue, AttributeNames=["QueueArn"])
    sns.subscribe(
        TopicArn=topic,
        Protocol="sqs",
        Endpoint=attributes["Attributes"]["QueueArn"],
        Attributes={"RawMessageDelivery": "true"},
    )

    publish_order_placed(sns, topic, order_id=7)

    messages = sqs.receive_message(QueueUrl=queue, WaitTimeSeconds=5)["Messages"]
    assert [json.loads(message["Body"]) for message in messages] == [{"order_id": 7}]
```

- Create clients with `endpoint_url` from the fixture. Production code receives the client or the address as a parameter; never hard-code an emulator address.
- Create topics, queues and buckets in the test or in a fixture, with the same attributes as the infrastructure code (raw delivery, dead-letter queue, filters).

## Consumers

| Behavior | How |
| --- | --- |
| Duplicate | Deliver the same message twice; one effect |
| Failure and retry | Make the handler fail, set visibility to 0 with `change_message_visibility`, receive again |
| Dead-letter queue | `maxReceiveCount` of 1 or 2; check that the message arrives |
| Partial batch failure | Call the Lambda handler with the event; check `batchItemFailures` |

## What it does not prove

- IAM permissions, quotas, encryption policies, real latency and delivery order.
- That the infrastructure code creates what the test creates.

State these limits in the report. If they matter, propose a few tests in a dedicated AWS account, run on demand and with the user's approval of the cost.
