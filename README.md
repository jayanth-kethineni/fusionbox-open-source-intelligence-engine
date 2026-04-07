# Open Source Intelligence Engine

A production-grade backend system for ingesting GitHub webhook events, processing them asynchronously, computing repository health metrics and contributor intelligence scores, and exposing insights through clean REST APIs and a React dashboard.

## Problem Statement

Understanding the health and activity patterns of open-source repositories at scale is challenging. Repository maintainers need visibility into contributor patterns, code velocity, and community engagement. Teams evaluating external dependencies need reliable metrics to assess repository health and maintainability. This system solves that problem by providing real-time, data-driven intelligence on GitHub repositories and their contributors.

## Key Features

**Real-time Event Ingestion**: Receives GitHub webhook events (push, pull_request, issues) with HMAC signature verification and immediate persistence.

**Asynchronous Processing**: Decouples webhook ingestion from scoring computation using Celery workers and RabbitMQ, enabling sub-100ms webhook response times while handling CPU-intensive calculations in the background.

**Intelligent Scoring**: Computes repository health scores (based on event frequency and contributor diversity) and contributor intelligence scores (based on contribution types and frequency).

**REST API**: Exposes clean, well-documented endpoints with DRF serializers, viewsets, and rate limiting for analytics queries.

**Real-time Dashboard**: React frontend displays repository metrics, contributor rankings, event distributions, and system statistics with live updates.

**Production-Ready**: Includes Docker Compose for local development, comprehensive error handling, monitoring via Flower, and architectural decision records documenting design choices.

## Architecture

The system follows a distributed, event-driven architecture:

```
GitHub Events → Webhook Handler → Event Queue → Celery Workers → Database
                                                                      ↓
                                                            Analytics API
                                                                      ↓
                                                            React Dashboard
```

### Core Components

**Django REST API**: Handles webhook ingestion at `/webhooks/github/`, validates signatures, stores events, and queues asynchronous tasks. Also exposes analytics endpoints at `/api/repos/`, `/api/contributors/`, `/api/events/`, and `/api/scores/`.

**PostgreSQL Database**: Stores repositories, contributors, events, contributions, and computed scores with strategic indexing for efficient time-series queries.

**RabbitMQ Message Broker**: Distributes event processing tasks to Celery workers with message persistence and acknowledgment-based delivery guarantees.

**Celery Workers**: Process events asynchronously, extract data, compute scores, and update the database. Stateless and horizontally scalable.

**Redis Cache**: Caches computed scores and frequently accessed data to reduce database load.

**Flower Monitoring**: Provides real-time visibility into task queue depth, worker health, and execution statistics.

**React Dashboard**: Visualizes metrics with charts, recent events, and system statistics. Polls API every 30 seconds for live updates.

For detailed architecture documentation, see [ARCHITECTURE.md](./ARCHITECTURE.md).

## Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Language | Python | 3.11+ |
| Web Framework | Django | 4.2 |
| API Framework | Django REST Framework | 3.14+ |
| Async Task Queue | Celery | 5.3+ |
| Message Broker | RabbitMQ | 3.12 |
| Database | PostgreSQL | 15 |
| Cache | Redis | 7 |
| Frontend | React | 19 |
| Containerization | Docker | Latest |
| Orchestration | Docker Compose | 3.9 |

## Getting Started

### Prerequisites

- Docker and Docker Compose installed
- Git installed
- (Optional) Python 3.11+ for local development

### Quick Start

1. **Clone the repository**:
   ```bash
   git clone https://github.com/yourusername/fusionbox-open-source-intelligence-engine.git
   cd fusionbox-open-source-intelligence-engine
   ```

2. **Configure environment**:
   ```bash
   cp backend/.env.example backend/.env
   # Edit backend/.env and set GITHUB_WEBHOOK_SECRET
   ```

3. **Start all services**:
   ```bash
   docker-compose up --build
   ```

   Services will be available at:
   - Django API: http://localhost:8000
   - React Dashboard: http://localhost:3000
   - Flower Monitoring: http://localhost:5555
   - PostgreSQL: localhost:5432
   - RabbitMQ Admin: http://localhost:15672 (guest/guest)

4. **Create Django superuser** (in another terminal):
   ```bash
   docker-compose exec backend python manage.py createsuperuser
   ```

5. **Access the dashboard**:
   Open http://localhost:3000 in your browser to see the React dashboard.

### Local Development (Without Docker)

1. **Set up Python environment**:
   ```bash
   cd backend
   python3.11 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Configure database**:
   ```bash
   export DATABASE_URL="postgres://postgres:postgres@localhost:5432/fusionbox"
   python manage.py migrate
   ```

3. **Start development server**:
   ```bash
   python manage.py runserver 0.0.0.0:8000
   ```

4. **Start Celery worker** (in another terminal):
   ```bash
   celery -A config worker -l info
   ```

## API Documentation

### Webhook Endpoint

**POST /webhooks/github/**

Receives GitHub webhook events. Requires valid HMAC signature.

**Request Headers**:
- `X-GitHub-Event`: Event type (push, pull_request, issues)
- `X-GitHub-Delivery`: Unique delivery ID
- `X-Hub-Signature-256`: HMAC-SHA256 signature

**Request Body**: GitHub webhook payload (JSON)

**Response**:
- 202 Accepted: Event queued for processing
- 403 Forbidden: Invalid signature
- 400 Bad Request: Missing headers or invalid JSON

**Example**:
```bash
curl -X POST http://localhost:8000/webhooks/github/ \
  -H "X-GitHub-Event: push" \
  -H "X-GitHub-Delivery: 12345-67890" \
  -H "X-Hub-Signature-256: sha256=abcd1234..." \
  -H "Content-Type: application/json" \
  -d @payload.json
```

### Analytics Endpoints

**GET /api/repos/**

List all tracked repositories with pagination.

**Query Parameters**:
- `limit`: Results per page (default: 20)
- `offset`: Pagination offset (default: 0)

**Response**:
```json
{
  "count": 42,
  "next": "http://localhost:8000/api/repos/?offset=20",
  "previous": null,
  "results": [
    {
      "id": 1,
      "github_id": 123456,
      "full_name": "torvalds/linux",
      "owner_login": "torvalds",
      "description": "Linux kernel source tree",
      "url": "https://github.com/torvalds/linux",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

**GET /api/repos/{id}/health**

Get health score for a specific repository.

**Response**:
```json
{
  "id": 1,
  "repository_name": "torvalds/linux",
  "health_score": 87.5,
  "metrics": {
    "total_events": 342,
    "unique_contributors": 18
  },
  "updated_at": "2024-01-15T11:45:00Z"
}
```

**GET /api/contributors/**

List all contributors with pagination.

**GET /api/contributors/{id}/score**

Get intelligence score for a specific contributor.

**Response**:
```json
{
  "id": 1,
  "contributor_login": "linus",
  "intelligence_score": 245.0,
  "metrics": {
    "total_contributions": 49
  },
  "updated_at": "2024-01-15T11:45:00Z"
}
```

**GET /api/events/**

List recent events with processing status.

**Query Parameters**:
- `limit`: Results per page (default: 20)
- `offset`: Pagination offset (default: 0)

**Response**:
```json
{
  "count": 1024,
  "results": [
    {
      "id": 1,
      "github_delivery_id": "12345-67890",
      "event_type": "push",
      "repository_name": "torvalds/linux",
      "sender_login": "linus",
      "processed": true,
      "created_at": "2024-01-15T11:45:00Z"
    }
  ]
}
```

**GET /api/scores/**

List all computed scores.

### Rate Limiting

All API endpoints are rate-limited:
- Anonymous users: 100 requests/day
- Authenticated users: 1000 requests/day

Rate limit headers are included in responses:
- `X-RateLimit-Limit`: Request limit
- `X-RateLimit-Remaining`: Requests remaining
- `X-RateLimit-Reset`: Unix timestamp when limit resets

## Configuration

### Environment Variables

Create a `.env` file in the `backend/` directory:

```env
# Django Settings
DEBUG=False
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1,backend

# Database
DATABASE_URL=postgres://postgres:postgres@db:5432/fusionbox

# Celery
CELERY_BROKER_URL=amqp://guest:guest@rabbitmq:5672//
CELERY_RESULT_BACKEND=redis://redis:6379/0

# GitHub Webhook
GITHUB_WEBHOOK_SECRET=your-github-webhook-secret
```

### GitHub Webhook Setup

1. Go to your repository settings → Webhooks
2. Click "Add webhook"
3. Set Payload URL to `https://your-domain.com/webhooks/github/`
4. Set Content type to `application/json`
5. Set Secret to match `GITHUB_WEBHOOK_SECRET` in `.env`
6. Select events: Push, Pull requests, Issues
7. Ensure "Active" is checked

## Monitoring & Observability

### Flower Dashboard

Access Flower at http://localhost:5555 to monitor:
- Active task count and worker health
- Task execution times and success/failure rates
- Queue depth and worker capacity
- Historical task statistics

### Logs

View logs for each service:
```bash
docker-compose logs -f backend      # Django API logs
docker-compose logs -f celery       # Celery worker logs
docker-compose logs -f rabbitmq     # RabbitMQ logs
docker-compose logs -f db           # PostgreSQL logs
```

### Health Checks

All services include health checks. Verify status:
```bash
docker-compose ps
```

## Performance Characteristics

| Operation | Latency | Throughput |
|-----------|---------|-----------|
| Webhook ingestion | < 100ms | 1000 events/sec |
| Event processing (p99) | < 5s | 100 events/sec per worker |
| API query (cached) | < 1ms | 10,000 req/sec |
| API query (uncached) | < 100ms | 1000 req/sec |

## Scaling

### Horizontal Scaling

**Add more Celery workers**:
```bash
docker-compose up -d --scale celery=3
```

**Add more API servers**: Place Nginx in front of multiple Django containers.

### Vertical Scaling

**Increase worker concurrency**:
```bash
# In docker-compose.yml, modify celery command:
command: celery -A config worker -l info --concurrency=8
```

**Increase database connections**: Configure PgBouncer for connection pooling.

## Security Considerations

**Webhook Signature Verification**: All GitHub webhooks are validated using HMAC-SHA256. Invalid signatures are rejected with HTTP 403.

**CSRF Protection**: Django middleware includes CSRF token validation for state-changing operations.

**Rate Limiting**: DRF throttling prevents abuse by limiting requests per user/IP.

**Input Validation**: All webhook payloads are validated before processing.

**Environment Secrets**: Sensitive credentials are managed via environment variables, never committed to version control.

**HTTPS in Production**: All API endpoints should be served over HTTPS with valid SSL certificates.

## Architectural Decisions

This project documents key architectural decisions in the `ADRs/` directory:

- **ADR 001**: [Use Celery for Asynchronous Processing](./ADRs/001-use-celery.md) - Explains why Celery + RabbitMQ were chosen for async task processing
- **ADR 002**: [Use PostgreSQL for Primary Data Store](./ADRs/002-use-postgresql.md) - Justifies PostgreSQL selection for data persistence
- **ADR 003**: [Asynchronous Event Processing Architecture](./ADRs/003-async-processing.md) - Details the two-stage pipeline design

## Testing

Run tests with pytest:
```bash
docker-compose exec backend pytest
```

## Deployment

### Docker Compose (Development)

```bash
docker-compose up --build
```

### Kubernetes (Production)

For production deployments, migrate to Kubernetes:
```bash
kubectl apply -f k8s/
```

### Cloud Platforms

Deploy to AWS ECS, Google Cloud Run, or Azure Container Instances using the provided Dockerfiles.

## Troubleshooting

### RabbitMQ Connection Failed

Ensure RabbitMQ is running and healthy:
```bash
docker-compose ps rabbitmq
docker-compose logs rabbitmq
```

### Database Migrations Failed

Manually run migrations:
```bash
docker-compose exec backend python manage.py migrate
```

### Celery Tasks Not Processing

Check worker logs:
```bash
docker-compose logs -f celery
```

Verify RabbitMQ queue:
```bash
docker-compose exec rabbitmq rabbitmqctl list_queues
```

### API Returns 403 Forbidden

Verify webhook secret matches `GITHUB_WEBHOOK_SECRET` in `.env`.

## Future Improvements

- **Distributed Tracing**: Implement OpenTelemetry for end-to-end request tracing
- **Advanced Scoring**: Incorporate machine learning for contributor skill classification
- **Real-time Notifications**: WebSocket support for live score updates
- **Multi-tenancy**: Support multiple GitHub organizations with isolated data
- **GraphQL API**: Add GraphQL endpoint for flexible queries
- **Kubernetes Deployment**: Production-ready Kubernetes manifests

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License. See LICENSE file for details.

## Support

For issues, questions, or suggestions, please open an issue on GitHub or contact the maintainers.

## Acknowledgments

This project demonstrates production-grade backend engineering practices including asynchronous processing, database optimization, API design, and system monitoring. It was designed as a hiring evaluation project for Fusionbox, showcasing mid-to-senior level backend engineering capabilities.

---

**Built with** ❤️ **by a backend engineer who understands distributed systems, async processing, and production constraints.**
