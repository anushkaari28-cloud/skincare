# Architecture

The application follows a small modular pipeline.

1. **Ingestion** converts authorised CSV exports into validated Pydantic records. Provenance travels with every record.
2. **Analysis** calls the OpenAI Chat Completions API for structured JSON when configured. A transparent keyword fallback supports offline demos and test runs.
3. **Semantic layer** offers TF-IDF similarity retrieval and KMeans grouping. This is a local baseline, not a hosted vector database.
4. **Opportunity engine** groups repeated themes and links each hypothesis to record IDs and excerpts. It never marks an idea as validated.
5. **Dashboard/reporting** presents counts, evidence, search and Markdown/CSV exports.

PostgreSQL can be configured through DATABASE_URL for the next persistence increment. The current dashboard operates in memory so a first run requires no database service.
