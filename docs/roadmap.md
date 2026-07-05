# QuerySense Roadmap

## Phase 1: Current Foundation

Completed or in place:

- Chat-first UI
- Live schema catalog
- Natural language to SQL translation
- Read-only SQL guardrails
- Join and aggregation handling
- Query history
- SQL repair loop
- Semantic cache

## Phase 2: Production Hardening

Next steps:

- Move semantic cache to Redis
- Add persistent query history storage
- Add role-based access control
- Enforce read-only DB credentials at the connection level
- Add better execution telemetry
- Add configurable query quotas

## Phase 3: Smarter Schema Intelligence

Next steps:

- Use embeddings for schema retrieval
- Index table and column descriptions
- Rank tables by semantic similarity
- Support larger schemas without context bloat
- Add table-level metadata summaries

## Phase 4: Richer Analytics

Next steps:

- Render charts directly in the frontend
- Add chart type suggestions
- Support trend detection and KPI cards
- Add natural-language explanation of results
- Add query comparison and insight summaries

## Phase 5: Multi-Database Expansion

Next steps:

- PostgreSQL support
- MySQL support
- Connector abstraction layer
- Database-specific SQL dialect handling

## Phase 6: Enterprise Features

Next steps:

- Workspace-level permissions
- Audit dashboards
- Export to CSV and PDF
- Shareable reports
- Scheduled queries
- Alerting on thresholds

## Suggested Release Narrative

1. Ship the current agentic SQLite product
2. Add Redis caching and persistent history
3. Add embeddings-based schema search
4. Add more visual analytics
5. Expand to multiple databases
6. Position the product as a general-purpose conversational data engine
