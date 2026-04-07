# ADR 002: Use PostgreSQL for Primary Data Store

## Status
Accepted

## Context
The system must reliably store repository metadata, contributor information, events, and computed scores. The data model includes complex relationships (repositories have many contributors, events reference both), and we need efficient querying for analytics and scoring calculations.

## Decision
We adopt **PostgreSQL 15** as the primary relational database for all persistent data storage.

### Rationale

1. **ACID Guarantees**: PostgreSQL provides full ACID compliance, ensuring data integrity even during concurrent writes and system failures. This is critical for financial-grade systems and audit trails.

2. **Advanced Indexing**: PostgreSQL supports multiple index types (B-tree, Hash, GiST, GIN) enabling efficient queries on complex data patterns. For this system, we use composite indexes on `(repository_id, created_at)` for time-series queries.

3. **JSON Support**: Native JSONB columns store flexible event payloads and metrics without schema migration overhead. JSONB supports indexing and efficient querying.

4. **Horizontal Scalability via Replication**: PostgreSQL streaming replication enables read replicas for analytics queries, separating OLTP from OLAP workloads.

5. **Cost-Effective**: Open-source, no licensing costs. Excellent performance-to-cost ratio compared to proprietary databases.

6. **Ecosystem**: Rich tooling (pgAdmin, pg_dump, logical replication) and mature driver support across all languages.

## Alternatives Considered

### Option A: MongoDB
- **Pros**: Flexible schema, horizontal sharding
- **Cons**: Weaker consistency guarantees, higher memory overhead, less efficient for relational queries

### Option B: DynamoDB
- **Pros**: Serverless, managed
- **Cons**: Vendor lock-in, expensive at scale, limited query flexibility, eventual consistency

### Option C: SQLite
- **Pros**: Zero configuration, embedded
- **Cons**: Single-writer limitation, poor concurrency, not suitable for multi-worker deployments

## Consequences

### Positive
- Strong data consistency for scoring calculations
- Efficient queries for analytics and reporting
- Easy backup and disaster recovery
- Mature ecosystem with proven reliability
- Supports complex relationships and constraints

### Negative
- Requires schema migrations for schema changes
- Vertical scaling limits (though replication helps)
- Operational overhead for backups and maintenance
- Connection pooling required for high concurrency

## Implementation Details

1. **Connection Pooling**: PgBouncer or Django's persistent connections to handle 100+ concurrent workers
2. **Indexing Strategy**: 
   - Primary keys on all tables
   - Composite index on `(repository_id, created_at)` for event queries
   - Index on `(contributor_id, created_at)` for contribution tracking
   - Partial index on `(processed=false)` for unprocessed events
3. **Backup Strategy**: Daily automated backups with 30-day retention
4. **Monitoring**: Query performance monitoring via pg_stat_statements

## References
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Indexing Best Practices](https://www.postgresql.org/docs/current/indexes.html)
- [JSONB Performance](https://www.postgresql.org/docs/current/datatype-json.html)
