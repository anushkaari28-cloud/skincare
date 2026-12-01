# AI Skincare Customer Research Engine

A portfolio-grade platform that turns authorised skincare reviews, survey responses, interview transcripts and community feedback into evidence-linked customer insights and product opportunity hypotheses.

## Capabilities
- Multi-file ingestion for CSV, Excel, PDF, Word and TXT customer feedback
- AI-assisted extraction of verbatim customer comments from unstructured documents, with a local paragraph-based fallback
- Editable human-review queue before analysis; source-file provenance retained
- CSV ingestion with record IDs, source provenance, URLs and collection dates
- Validated feedback records and duplicate-ID handling
- OpenAI-assisted structured analysis with a local keyword fallback
- Pain points, unmet needs, motivations, buying triggers, objections and desired attributes
- Evidence-linked product opportunity hypotheses with source diversity and validation plans
- Monthly theme counts and conservative momentum labels
- TF-IDF semantic search and feedback clustering
- Streamlit dashboard with research visualisations and CSV/Markdown exports
- Optional SQLAlchemy persistence (SQLite default; PostgreSQL-ready)
- Docker configuration, Render Blueprint deployment, and GitHub Actions tests

## Quick start
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
streamlit run app.py
```

Add an OpenAI key to `.env` to enable model-assisted analysis:
```env
OPENAI_API_KEY=your_key
OPENAI_MODEL=gpt-4.1-mini
```
Never commit `.env` or real customer data.

## Input data
Upload one or more CSV, XLSX, PDF, DOCX or TXT files in the dashboard. For tabular data, SkinScope detects common feedback column names (such as `text`, `feedback`, `review`, `comment` and `response`). For documents, it extracts text and uses AI to identify verbatim customer feedback units when an API key is configured; otherwise it segments paragraphs and lists. Review and edit extracted records before analysis. Source file names are retained. See [docs/INGESTION.md](docs/INGESTION.md).

The included sample data is synthetic and intended only to demonstrate application behaviour. Do not cite it as actual customer research.

## Persistence
Saving is opt-in in the dashboard. Set `DATABASE_URL` to a SQLAlchemy connection string to choose a database; otherwise the optional storage service uses local SQLite. Local disk may be ephemeral on hosted platforms. For production, use managed PostgreSQL with a compatible driver and appropriate access controls.

## Run tests
```bash
pytest
```

## Docker
```bash
docker build -t skincare-research .
docker run --rm -p 8501:8501 --env-file .env skincare-research
```

## Architecture
```text
Authorised CSV exports
        |
Ingestion + validation + provenance
        |
AI analysis / transparent local fallback
        |
Insights + evidence IDs + theme trends
        |
Opportunity hypotheses + validation plans
        |
Streamlit dashboard + CSV / Markdown reports
        |
Optional SQLAlchemy persistence
```
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/SECURITY.md](docs/SECURITY.md) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Responsible use and limitations
Only process data you are authorised to use. Respect platform terms, API permissions, consent, retention requirements and applicable privacy law. Reddit ingestion is based on authorised exports/API access; this project does not bypass access controls or scrape behind login walls.

Sentiment and themes are estimates, not objective truth. Trend direction is descriptive and requires multiple observed periods. Opportunity scores are within-dataset research prioritisation signals, not market size, revenue forecasts or validated demand. AI analysis can be wrong and should be reviewed by a human. This tool is not medical advice.

## Licence
MIT. See [LICENSE](LICENSE).
