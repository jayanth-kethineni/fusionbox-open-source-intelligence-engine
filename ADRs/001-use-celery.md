# ADR 001: Use Celery for Asynchronous Event Processing

## Status
Accepted

## Context
The system needs to process GitHub webhook events asynchronously to avoid blocking HTTP responses and to handle high-volume event ingestion. Webhook payloads can be computationally expensive (scoring calculations, database updates), and synchronous processing would create unacceptable latency for API clients.

### Problem Statement
- GitHub webhooks expect fast acknowledgment (< 30 seconds)
- Scoring calculations are CPU-intensive and should not block webhook ingestion
- Event processing must be resilient to failures and support retries
- The system must scale horizontally to handle traffic spikes

## Decision
We adopt **Celery** with **RabbitMQ** as the message broker for asynchronous task processing.

### Rationale

1. **Proven Scalability**: Celery is battle-tested in production systems at scale. It handles millions of tasks daily at companies like Instagram and Spotify.

2. **RabbitMQ Reliability**: RabbitMQ provides:
   - Message persistence (durability across restarts)
   - Acknowledgment-based delivery guarantees
   - Dead-letter queues for failed tasks
   - Clustering for high availability

3. **Separation of Concerns**: 
   - API layer remains responsive
   - Processing layer can scale independently
   - Easy to add new task types without modifying webhook handler

4. **Monitoring & Observability**: Flower provides real-time task monitoring and debugging capabilities.

5. **Retry Mechanism**: Built-in exponential backoff and max retry configuration prevents cascading failures.

## Alternatives Considered

### Option A: Synchronous Processing
- **Pros**: Simpler implementation
- **Cons**: Blocks webhook handler, poor latency, cannot scale horizontally

### Option B: AWS SQS + Lambda
- **Pros**: Serverless, managed service
- **Cons**: Vendor lock-in, cold start latency, cost at scale

### Option C: Apache Kafka
- **Pros**: High throughput, event streaming
- **Cons**: Overkill for current scale, operational complexity, requires cluster management

## Consequences

### Positive
- Webhook handler responds in < 100ms
- Event processing is decoupled from ingestion
- Easy to add retry logic and error handling
- Can monitor task queue depth and worker health
- Scales to millions of events per day

### Negative
- Additional infrastructure (RabbitMQ broker)
- Requires understanding of distributed task semantics (idempotency, ordering)
- Potential for message loss if not configured correctly
- Debugging distributed failures is more complex

## Implementation Details

1. **Task Definition**: `process_github_event(event_id)` is idempotent
2. **Retry Policy**: 3 retries with exponential backoff (2s, 4s, 8s)
3. **Dead Letter Queue**: Failed tasks after max retries go to DLQ for manual inspection
4. **Worker Count**: Scales based on queue depth (auto-scaling in production)

## References
- [Celery Documentation](https://docs.celeryproject.io/)
- [RabbitMQ Best Practices](https://www.rabbitmq.com/best-practices.html)
- [Flower Monitoring](https://flower.readthedocs.io/)
