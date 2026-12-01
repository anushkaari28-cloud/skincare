# Ingestion guide

CSV must contain a `text` column. Recommended fields: `record_id`, `source`, `source_url`, `collected_at`, `product_category`, `language`, `is_synthetic`.

Accepted source values: review, reddit, survey, interview, csv, other. Missing IDs are generated deterministically from source, row index and text. Blank records are skipped; duplicate IDs are ignored.

For Reddit or review platforms, use official APIs or exports where authorised. Preserve the original URL and collection timestamp. This project deliberately does not include a scraper or access-control bypass.
