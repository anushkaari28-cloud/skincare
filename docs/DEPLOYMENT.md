# Deployment

## Streamlit Community Cloud
1. Push this repository to GitHub.
2. In Streamlit Community Cloud, create an app from this repository and select `app.py`.
3. Add `OPENAI_API_KEY` and `OPENAI_MODEL` as app secrets if model-assisted analysis is required.
4. For durable storage, add a managed PostgreSQL `DATABASE_URL` secret and install the optional driver using `pip install -e ".[postgres]"` (or add `psycopg[binary]` to the deployment requirements).
5. Deploy and inspect application logs.

Do not put secrets in source files or commit a local `.env`. Hosted local filesystems may be ephemeral: do not rely on local SQLite for durable production storage.

## Docker
```bash
docker build -t skincare-research .
docker run --rm -p 8501:8501 --env-file .env skincare-research
```
Open `http://localhost:8501`.

For PostgreSQL inside Docker, install the optional dependency in the image build or add `psycopg[binary]` to `requirements.txt`, then supply a PostgreSQL `DATABASE_URL`.

## Production checklist
- Use managed PostgreSQL with backups, restricted credentials and access controls.
- Restrict app access before processing private interview or survey data.
- Configure retention/deletion and a lawful basis for personal data processing.
- Review OpenAI data-processing terms and organisational policies before sending feedback to the API.
- Add monitoring, rate limits, upload-size limits and error reporting.
- Validate AI outputs with a human researcher; do not use the output for health advice or product safety decisions.
