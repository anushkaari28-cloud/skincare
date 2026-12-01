# Smart ingestion guide

SkinScope accepts multiple files in one upload: CSV, XLSX, XLS, PDF, DOCX and TXT.

## How it works

1. **Upload raw feedback.** Companies can upload review exports, survey spreadsheets, interview transcripts and text documents together.
2. **Extract.** CSV/Excel rows are read as tables. PDF, Word and text documents are converted to text locally.
3. **Organise.** If `OPENAI_API_KEY` is configured, the engine attempts to identify distinct, verbatim skincare customer feedback excerpts. It does not intentionally summarise or invent comments. If AI extraction is unavailable, a local paragraph/list segmentation fallback is used.
4. **Review.** The app displays an editable review table. Correct source/category fields, edit text or delete irrelevant rows before analysis.
5. **Analyse.** Only the reviewed rows are passed to the existing skincare analysis engine.

## Tabular exports

For CSV and Excel, SkinScope recognises common feedback column names: `text`, `feedback`, `review`, `comment`, `response`, `message`, `content`, `customer_feedback` and `customer_comment`. It also looks for common source, date and product/category fields. A single free-text column can be used if it cannot find a known name.

## Provenance and limitations

The original filename is retained in the review table. Tabular fields such as record ID, source, date and URL are retained when available. Document extraction cannot reliably infer missing source/date/customer metadata; unknown values remain unknown or are set to a neutral default. PDF extraction requires text-based PDFs; scanned/image-only PDFs need OCR, which is not included yet.

AI extraction sends document text (up to 60,000 characters per document) to the configured OpenAI API. Do not upload personal or sensitive data unless you have a lawful basis and appropriate consent/permissions. Review AI output before use. No uploaded records are saved automatically; database saving remains an explicit opt-in. Direct platform integrations and multi-company account isolation are not implemented in this phase.

For Reddit or review platforms, use official APIs or exports where authorised. This project does not bypass access controls or scrape behind login walls.
