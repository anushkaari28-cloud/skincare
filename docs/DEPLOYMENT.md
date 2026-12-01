# Deployment

## Streamlit Community Cloud
1. Push the repository to GitHub.
2. In Streamlit Community Cloud, create an app from this repository and select `app.py`.
3. Add `OPENAI_API_KEY` and `OPENAI_MODEL` as app secrets if model-assisted analysis is required.
4. Add `DATABASE_URL` only when using a managed PostgreSQL database. Install a compatible PostgreSQL driver in the deployment environment (for example, add `psycopg[binary]` to requirements).
5. Deploy and check the app logs.

Do not put secrets in source files or commit a local `.env`. Streamlit Community Cloud's local filesystem should be treated as ephemeral: do not rely on a local SQLite file for durable production storage.

## Docker
```bash
docker build -t skincare-research .
docker run --rm -p 8501:8501 --env-file .env skincare-research
```
Open `http://localhost:8501`.

## Production checklist
- Use managed PostgreSQL with backups and access controls.
- Restrict app access before processing private interview or survey data.
- Configure retention/deletion and a lawful basis for personal data processing.
- Review OpenAI data-processing terms and your organisation's policy before sending feedback to the API.
- Add monitoring, rate limits, request-size limits and error reporting.
- Validate AI outputs with a human researcher; do not use the output for health advice or product safety decisions.
