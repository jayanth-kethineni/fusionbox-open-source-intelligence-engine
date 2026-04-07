# ADR 003: Asynchronous Event Processing Architecture

## Status
Accepted

## Context
GitHub webhook events arrive unpredictably and must be acknowledged quickly. Computing repository health and contributor scores is computationally expensive and should not block the webhook ingestion path. The system must handle traffic spikes without dropping events.

## Decision
Implement a two-stage pipeline: (1) fast webhook ingestion with event persistence, (2) asynchronous background processing with Celery workers.

### Architecture

```
GitHub Webhook
    ↓
[Webhook Handler] → Validate signature → Store Event → Queue Task → Return 202
    ↓
[Celery Task Queue] → process_github_event(event_id)
    ↓
[Celery Worker] → Extract data → Compute scores → Update database
    ↓
[Redis Cache] → Cache computed scores for fast retrieval
```

### Rationale

1. **Decoupled Ingestion and Processing**: The webhook handler completes in < 100ms by only storing the raw event and queuing a task. Processing happens asynchronously.

2. **Resilience**: If a worker crashes mid-task, RabbitMQ re-queues the task. Failed tasks are retried with exponential backoff.

3. **Horizontal Scalability**: Add more Celery workers to increase throughput. Workers are stateless and can be scaled up/down dynamically.

4. **Observability**: Flower provides real-time visibility into task queue depth, worker health, and task execution times.

5. **Idempotency**: Each task is idempotent (processing the same event twice produces the same result), enabling safe retries.

## Processing Pipeline

### Stage 1: Webhook Ingestion (Synchronous)
1. Receive GitHub webhook
2. Verify HMAC signature
3. Deserialize JSON payload
4. Store raw event in database
5. Queue `process_github_event` task
6. Return HTTP 202 Accepted

**SLA**: < 100ms

### Stage 2: Event Processing (Asynchronous)
1. Retrieve event from database
2. Extract repository and contributor data
3. Compute contribution points based on event type
4. Update contributor intelligence score
5. Update repository health score
6. Mark event as processed

**SLA**: < 5 seconds (p99)

## Failure Handling

- **Webhook Validation Fails**: Return HTTP 403 Forbidden (no task queued)
- **Task Queuing Fails**: Return HTTP 500 (RabbitMQ down)
- **Task Execution Fails**: Retry with exponential backoff (2s, 4s, 8s), then dead-letter queue
- **Database Connection Fails**: Worker reconnects automatically

## Monitoring & Alerting

1. **Queue Depth**: Alert if queue > 10,000 tasks (indicates worker shortage)
2. **Task Latency**: Alert if p99 > 10 seconds (indicates performance degradation)
3. **Worker Health**: Alert if any worker is offline for > 5 minutes
4. **Dead Letter Queue**: Alert if any tasks enter DLQ (indicates systematic failure)

## Consequences

### Positive
- Webhook handler is fast and responsive
- Processing scales independently
- Resilient to worker failures
- Easy to add new processing steps
- Clear separation of concerns

### Negative
- Increased operational complexity
- Requires monitoring and alerting
- Potential for stale data (scores computed asynchronously)
- Debugging distributed failures is harder

## Trade-offs

**Latency vs. Throughput**: We prioritize throughput (handling spikes) over latency (scores computed immediately). Scores are eventually consistent, not real-time.

**Consistency vs. Availability**: We choose availability (system stays up even if workers are slow) over strong consistency (scores always up-to-date).

## References
- [Celery Task Routing](https://docs.celeryproject.io/en/stable/userguide/routing.html)
- [RabbitMQ Message Durability](https://www.rabbitmq.com/confirms.html)
- [Idempotent Operations](https://en.wikipedia.org/wiki/Idempotence)
