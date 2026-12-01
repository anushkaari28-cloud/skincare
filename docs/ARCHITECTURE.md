# Architecture

The application follows a modular pipeline.

1. **Ingestion** converts authorised CSV exports into validated Pydantic records. Provenance travels with every record.
2. **Analysis** calls the OpenAI Chat Completions API for structured JSON when configured. A transparent keyword fallback supports offline demos and test runs.
3. **Semantic layer** offers TF-IDF similarity retrieval and KMeans grouping. This is a local baseline, not a hosted vector database.
4. **Opportunity engine** groups repeated themes and links each hypothesis to record IDs and excerpts. It never marks an idea as validated.
5. **Persistence** provides SQLAlchemy feedback storage. SQLite is the zero-configuration default; set DATABASE_URL to a PostgreSQL SQLAlchemy URL for PostgreSQL. Install the optional PostgreSQL driver with `pip install "psycopg[binary]"`.
6. **Dashboard/reporting** presents counts, evidence, search and Markdown/CSV exports.

The Streamlit demo currently processes uploaded data in memory. Persistence is exposed as a reusable service so deployments can explicitly choose when to store authorised records.
