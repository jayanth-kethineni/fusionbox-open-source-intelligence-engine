# System Architecture: Open Source Intelligence Engine

## Overview

The Open Source Intelligence Engine is a production-grade system designed to ingest GitHub webhook events, process them asynchronously, compute repository health and contributor intelligence scores, and expose insights through REST APIs and a React dashboard.

## High-Level Architecture

```
GitHub Events → Webhook Handler → Event Queue → Celery Workers → Database
                                                                      ↓
                                                            Analytics API
                                                                      ↓
                                                            React Dashboard
```

## Component Details

### 1. GitHub Webhook Ingestion

The system receives GitHub webhook events (push, pull_request, issues) at the `/webhooks/github/` endpoint. The webhook handler performs three critical functions: HMAC signature verification for security, payload validation to ensure data integrity, and immediate event persistence to the database. After queuing an asynchronous processing task, the handler returns HTTP 202 Accepted within 100 milliseconds, ensuring GitHub's webhook delivery expectations are met.

### 2. Message Queue (RabbitMQ)

RabbitMQ serves as the central message broker for the system. It receives task messages from the webhook handler and distributes them to available Celery workers. RabbitMQ provides message persistence (events survive broker restarts), acknowledgment-based delivery guarantees (tasks are not lost), and dead-letter queue support for failed tasks. The broker is configured with durable queues and persistent messages to ensure no event is lost.

### 3. Asynchronous Processing (Celery Workers)

Celery workers consume tasks from the RabbitMQ queue and execute the `process_github_event` function. Each worker independently extracts repository and contributor data from the event payload, computes contribution points based on event type (push = 1 point, PR opened = 5 points, PR merged = 10 points), updates contributor intelligence scores, and updates repository health scores. Workers are stateless and horizontally scalable—adding more workers increases throughput.

### 4. Data Storage (PostgreSQL)

PostgreSQL stores all persistent data with the following schema:

- **Repository**: Tracks GitHub repositories with metadata (name, owner, description, URL)
- **Contributor**: Stores GitHub user information (login, avatar, profile URL)
- **Event**: Raw webhook events with full JSON payload and processing status
- **Contribution**: Normalized contribution records linking contributors to repositories
- **Score**: Computed health scores for repositories and intelligence scores for contributors

Strategic indexing on `(repository_id, created_at)` and `(contributor_id, created_at)` enables efficient time-series queries for analytics.

### 5. Cache Layer (Redis)

Redis caches computed scores and frequently accessed data to reduce database load. The cache is populated by Celery workers after score computation and is invalidated when new events are processed for the same repository or contributor.

### 6. REST API (Django REST Framework)

The analytics API exposes four main endpoints:

- `GET /api/repos/` - List all tracked repositories
- `GET /api/repos/{id}/health` - Get health score for a specific repository
- `GET /api/contributors/` - List all contributors
- `GET /api/contributors/{id}/score` - Get intelligence score for a contributor
- `GET /api/events/` - List recent events with processing status
- `GET /api/scores/` - List all computed scores

All endpoints support pagination, filtering, and include DRF throttling (100 requests/day for anonymous users, 1000/day for authenticated users).

### 7. Frontend Dashboard (React)

The React dashboard provides real-time visualization of system metrics:

- Repository health score trends (bar chart)
- Contributor intelligence score rankings (line chart)
- Event type distribution (pie chart)
- Recent event feed with processing status
- System statistics (total events, active repositories, contributors)

The dashboard polls the API every 30 seconds to refresh data.

### 8. Monitoring (Flower)

Flower provides real-time monitoring of the Celery task queue:

- Active task count and worker health
- Task execution times and success/failure rates
- Queue depth and worker capacity
- Historical task statistics

Access Flower at `http://localhost:5555` for operational insights.

## Data Flow

### Webhook Ingestion Flow

1. GitHub sends POST request to `/webhooks/github/` with event payload
2. Webhook handler verifies HMAC signature using `GITHUB_WEBHOOK_SECRET`
3. Handler deserializes JSON payload and extracts delivery ID
4. Event is stored in database with `processed=False`
5. `process_github_event` task is queued to RabbitMQ
6. Handler returns HTTP 202 Accepted (< 100ms)

### Event Processing Flow

1. Celery worker retrieves task from RabbitMQ queue
2. Worker fetches event from database by ID
3. Worker extracts repository data (owner, name, URL)
4. Worker extracts contributor data (login, avatar)
5. Worker computes contribution points based on event type
6. Worker creates Contribution record in database
7. Worker updates Contributor intelligence score (sum of all contribution points)
8. Worker updates Repository health score (weighted combination of event count and unique contributors)
9. Worker caches updated scores in Redis
10. Worker marks event as `processed=True`
11. If any step fails, task is retried with exponential backoff (2s, 4s, 8s)

### Analytics Query Flow

1. Client requests `/api/repos/{id}/health`
2. API checks Redis cache for score
3. If cache hit, return cached score (< 1ms)
4. If cache miss, query database and cache result
5. Return score with metrics (total events, unique contributors)

## Deployment Architecture

All components run in Docker containers orchestrated by docker-compose:

| Service | Container | Port | Purpose |
|---------|-----------|------|---------|
| PostgreSQL | fusionbox-db | 5432 | Primary data store |
| RabbitMQ | fusionbox-rabbitmq | 5672 | Message broker |
| Redis | fusionbox-redis | 6379 | Cache and result backend |
| Django | fusionbox-backend | 8000 | REST API server |
| Celery | fusionbox-celery | N/A | Async task workers |
| Flower | fusionbox-flower | 5555 | Monitoring dashboard |
| React | fusionbox-frontend | 3000 | Web dashboard |

## Scaling Strategy

### Horizontal Scaling

**Add more Celery workers**: Deploy additional `fusionbox-celery` containers to increase event processing throughput. Workers are stateless and automatically load-balance via RabbitMQ.

**Database read replicas**: Configure PostgreSQL streaming replication for analytics queries, separating OLTP (writes) from OLAP (reads).

**Load balancer**: Place Nginx or HAProxy in front of Django API servers for horizontal scaling.

### Vertical Scaling

**Worker concurrency**: Increase `--concurrency` flag in Celery to process multiple tasks per worker.

**Database connection pooling**: Use PgBouncer to manage 100+ concurrent connections.

**Redis memory**: Increase Redis memory limit for larger caches.

## Failure Modes & Recovery

### Webhook Handler Fails
- GitHub retries webhook delivery (up to 25 times over 3 days)
- No data loss (event not yet queued)

### RabbitMQ Broker Down
- Webhook handler returns HTTP 500
- GitHub retries webhook delivery
- Once broker recovers, queued tasks are processed

### Celery Worker Crashes
- RabbitMQ re-queues task to another available worker
- Task is retried up to 3 times with exponential backoff
- Failed tasks enter dead-letter queue for manual inspection

### Database Connection Lost
- Celery worker reconnects automatically
- Task is retried
- No data loss (database is persistent)

### Redis Cache Unavailable
- API queries database directly (slower but correct)
- Cache is repopulated when Redis recovers

## Security Considerations

1. **Webhook Signature Verification**: All GitHub webhooks are validated using HMAC-SHA256 signature verification. Invalid signatures are rejected with HTTP 403.

2. **CSRF Protection**: Django middleware includes CSRF token validation for state-changing operations.

3. **Rate Limiting**: DRF throttling limits API requests to 100/day for anonymous users and 1000/day for authenticated users, preventing abuse.

4. **Input Validation**: All webhook payloads are validated before processing. Invalid data is rejected and logged.

5. **Database Credentials**: Sensitive credentials (database password, webhook secret) are managed via environment variables and never committed to version control.

6. **HTTPS in Production**: All API endpoints should be served over HTTPS with valid SSL certificates.

## Performance Characteristics

| Operation | Latency | Throughput |
|-----------|---------|-----------|
| Webhook ingestion | < 100ms | 1000 events/sec |
| Event processing (p99) | < 5s | 100 events/sec per worker |
| Score computation | < 1s | N/A |
| API query (cached) | < 1ms | 10,000 req/sec |
| API query (uncached) | < 100ms | 1000 req/sec |

## Monitoring & Alerting

1. **Queue Depth**: Alert if RabbitMQ queue > 10,000 tasks (indicates worker shortage)
2. **Task Latency**: Alert if p99 task execution time > 10 seconds
3. **Worker Health**: Alert if any worker offline for > 5 minutes
4. **Dead Letter Queue**: Alert if tasks enter DLQ (indicates systematic failure)
5. **Database Connection Pool**: Alert if connection pool exhausted
6. **API Error Rate**: Alert if error rate > 1%

## Future Improvements

1. **Distributed Tracing**: Implement OpenTelemetry for end-to-end request tracing
2. **Advanced Scoring**: Incorporate machine learning for contributor skill classification
3. **Real-time Notifications**: WebSocket support for live score updates
4. **Multi-tenancy**: Support multiple GitHub organizations with isolated data
5. **GraphQL API**: Add GraphQL endpoint for more flexible queries
6. **Kubernetes Deployment**: Migrate from docker-compose to Kubernetes for production
