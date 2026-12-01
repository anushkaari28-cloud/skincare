# Deployment

## Render (Blueprint)
The repository includes a `render.yaml` Blueprint for a free Docker web service.

1. Connect your GitHub account to Render and select **New → Blueprint**.
2. Select `anushkaari28-cloud/skincare` and confirm the Blueprint service.
3. Wait for the first build and deploy to finish. Render will provide a public `onrender.com` URL.
4. The dashboard works without an OpenAI key using the local keyword-analysis fallback. To enable model-assisted analysis, add `OPENAI_API_KEY` in the Render service's Environment settings. Keep the key out of GitHub.
5. If you later add private customer research, restrict access and configure managed PostgreSQL before using persistent storage.

The free web service may spin down after inactivity and take time to wake up. Its local filesystem is ephemeral; do not rely on local SQLite for durable production storage.

## Streamlit Community Cloud
1. In Streamlit Community Cloud, create an app from this repository and select `app.py`.
2. Add `OPENAI_API_KEY` and `OPENAI_MODEL` as app secrets if model-assisted analysis is required.
3. For durable storage, add a managed PostgreSQL `DATABASE_URL` secret and install the optional driver using `pip install -e ".[postgres]"` (or add `psycopg[binary]` to deployment requirements).
4. Deploy and inspect application logs.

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
