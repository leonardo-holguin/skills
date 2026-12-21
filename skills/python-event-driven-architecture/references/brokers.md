# Brokers

Choose by the operation the team can sustain; prefer the managed service of the current cloud.

| Broker | Best for | Note |
| --- | --- | --- |
| SNS/SQS, EventBridge | AWS | See [aws.md](aws.md) |
| Google Pub/Sub, Azure Service Bus | Their cloud | Same rules; check ordering and DLQ options |
| RabbitMQ | Routing and work queues, self-hosted | Durable quorum queues, publisher confirms, manual ack |
| Kafka, Redpanda | High volume, replay, several readers of a stream | Needs operational capacity |
| Redis Streams | Redis already in use, moderate load | Durability depends on Redis persistence; DLQ is manual |
| PostgreSQL table | One application, low volume | `FOR UPDATE SKIP LOCKED`; no broker needed |

Python clients: FastStream (Kafka, RabbitMQ, NATS, Redis) or the native client.

## Kafka differences

- Partition key = entity id gives order per entity.
- Disable automatic offset commits; commit after the database transaction.
- A failing message blocks its partition: after limited retries, publish it to a DLQ topic and continue.
- Consumers above the number of partitions stay idle.
- "Exactly once" covers Kafka to Kafka only; database effects still need idempotency.
