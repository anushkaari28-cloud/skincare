import hashlib
from pathlib import Path
import pandas as pd
from .models import FeedbackRecord

REQUIRED_COLUMNS = {"text"}

def stable_id(text: str, source: str, index: int) -> str:
    digest = hashlib.sha256(f"{source}|{index}|{text}".encode()).hexdigest()[:12]
    return f"fb-{digest}"

def records_from_dataframe(df: pd.DataFrame, source_override: str | None = None) -> list[FeedbackRecord]:
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required CSV column(s): {', '.join(sorted(missing))}")
    records, seen = [], set()
    for index, row in df.iterrows():
        text = str(row.get("text", "")).strip()
        if not text or text.lower() == "nan":
            continue
        source = source_override or str(row.get("source", "csv") or "csv").lower()
        if source not in {"review", "reddit", "survey", "interview", "csv", "other"}:
            source = "other"
        record_id = str(row.get("record_id", "")).strip()
        if not record_id or record_id.lower() == "nan":
            record_id = stable_id(text, source, int(index))
        if record_id in seen:
            continue
        seen.add(record_id)
        collected = row.get("collected_at", None)
        kwargs = dict(record_id=record_id, text=text, source=source,
                      product_category=str(row.get("product_category", "unspecified")),
                      language=str(row.get("language", "en")),
                      source_url=None if pd.isna(row.get("source_url")) else str(row.get("source_url")),
                      is_synthetic=str(row.get("is_synthetic", "false")).lower() in {"true", "1", "yes"})
        if collected is not None and not pd.isna(collected) and str(collected).strip():
            kwargs["collected_at"] = pd.to_datetime(collected, utc=True).to_pydatetime()
        records.append(FeedbackRecord(**kwargs))
    return records

def load_csv(path: str | Path) -> list[FeedbackRecord]:
    return records_from_dataframe(pd.read_csv(path))
