# Architecture

1. **Ingestion:** authorised CSV exports become validated Pydantic feedback records. IDs, source labels, collection dates and source URLs are retained.
2. **Analysis:** OpenAI-assisted structured extraction is optional. A local keyword fallback keeps the demo usable without an API key. Evidence quotes are checked against the original text.
3. **Semantic layer:** TF-IDF similarity and KMeans clusters provide local discovery tools. They are baseline text analytics, not a hosted embedding service.
4. **Trend layer:** feedback themes are bucketed by collection month. Momentum is labelled only when a theme appears in at least two observed months; counts are descriptive, not market-growth measures.
5. **Opportunity engine:** repeated themes are deduplicated by record ID, linked to source excerpts, and prioritised using within-dataset frequency and source diversity. Every output remains an unvalidated hypothesis.
6. **Persistence:** SQLAlchemy supports optional SQLite or PostgreSQL storage. The dashboard makes saving opt-in.
7. **Presentation:** Streamlit renders sentiment, complaints, trends, clusters, search, opportunity evidence and downloadable reports.

## Data flow
```text
Authorised CSV
  -> validation + provenance
  -> analysis
  -> evidence-linked themes
  -> trend and opportunity hypotheses
  -> dashboard and exports
  -> optional database storage
```
