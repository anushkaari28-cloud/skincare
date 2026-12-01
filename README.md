# AI Skincare Customer Research Engine

A portfolio-grade research platform that turns skincare reviews, survey responses, interview transcripts and permitted community feedback into evidence-linked customer insights and product opportunity hypotheses.

> **Evidence integrity:** synthetic demo records are labelled as synthetic. AI-generated classifications and hypotheses are never represented as customer statements or commercial validation.

## Features
- CSV ingestion with source, URL, collection date and record ID provenance
- Text cleaning, duplicate checks and Pydantic validation
- OpenAI structured feedback analysis (optional; local keyword fallback works without a key)
- Pain points, needs, motivations, triggers, complaints, desired attributes, objections and categories
- Evidence-linked opportunity hypotheses with validation recommendations
- TF-IDF semantic similarity and clustering (optional dependencies)
- Streamlit dashboard, feedback search and downloadable CSV/Markdown reports
- PostgreSQL-ready SQLAlchemy storage configuration; SQLite is the zero-config default
- Automated tests and GitHub Actions

## Quick start
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
streamlit run app.py
```

Add your OpenAI key to `.env` to enable model-assisted analysis:
```env
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4.1-mini
```
Never commit `.env` or real customer data.

## Use your own feedback
Upload a CSV in the dashboard or use `data/sample_feedback.csv`. Required column: `text`. Recommended columns: `record_id, source, source_url, collected_at, product_category, language`. The ingestion layer preserves provenance and rejects blank feedback. See [docs/INGESTION.md](docs/INGESTION.md).

## Run tests
```bash
pytest
```

## Architecture
```text
CSV / surveys / transcripts / permitted API exports
                 |
           ingestion + validation
                 |
        normalised feedback records
                 |
    AI analysis (or transparent local fallback)
                 |
 insights + evidence IDs + hypotheses
        |                    |
 semantic search       opportunity engine
        |                    |
        +---- Streamlit dashboard ----+
                 |
       CSV / Markdown research export
```
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/SECURITY.md](docs/SECURITY.md).

## Data collection and responsible use
Only ingest data you are authorised to process. Respect platform terms, API permissions, rate limits, consent, retention policies and applicable privacy law. Do not scrape behind login walls, bypass controls, or upload sensitive personal data. Reddit ingestion is intentionally designed around authorised exports/API integrations rather than scraping.

## Limitations
Sentiment and themes are estimates, not objective truth. Keyword fallback is deliberately simple. Embedding similarity is TF-IDF based locally; production vector search can be added behind the embedding interface. Opportunity scores prioritise research hypotheses, not revenue forecasts or validated market demand. This is a research aid, not medical advice.

## Roadmap
1. Ingestion and validation
2. Evidence-grounded AI analysis
3. Similarity and clustering
4. Opportunity discovery
5. Dashboard and report export
6. PostgreSQL deployment and authorised source connectors

## License
MIT. See [LICENSE](LICENSE).
