"""Multi-format, low-friction ingestion for unstructured skincare customer feedback.

Files are parsed locally. Optional AI structuring sends extracted text to the configured
OpenAI API; users must review the editable records before analysis or persistence.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
from typing import Any

import pandas as pd

from .models import FeedbackRecord

TEXT_COLUMNS = ("text", "feedback", "review", "comment", "response", "message",
                "content", "customer_feedback", "customer_comment")
SOURCE_COLUMNS = ("source", "channel", "platform", "feedback_source")
DATE_COLUMNS = ("collected_at", "date", "created_at", "timestamp", "review_date")
CATEGORY_COLUMNS = ("product_category", "product", "category", "product_name")


def _first_value(row: pd.Series, candidates: tuple[str, ...], default: str = "") -> str:
    lookup = {str(col).strip().lower(): col for col in row.index}
    for candidate in candidates:
        if candidate in lookup and pd.notna(row[lookup[candidate]]):
            value = str(row[lookup[candidate]]).strip()
            if value and value.lower() != "nan":
                return value
    return default


def stable_id(text: str, source: str, index: int) -> str:
    digest = hashlib.sha256(f"{source}|{index}|{text}".encode()).hexdigest()[:12]
    return f"fb-{digest}"


def records_from_dataframe(df: pd.DataFrame, source_override: str | None = None) -> list[FeedbackRecord]:
    if df.empty:
        return []
    normalised = {str(col).strip().lower(): col for col in df.columns}
    text_col = next((normalised[name] for name in TEXT_COLUMNS if name in normalised), None)
    if text_col is None:
        # Accept common exports where each row contains a single free-text field.
        candidates = [col for col in df.columns if df[col].dtype == "object"]
        if len(candidates) == 1:
            text_col = candidates[0]
        else:
            raise ValueError("Could not identify a feedback column. Rename the relevant column to 'text' or 'feedback'.")
    records: list[FeedbackRecord] = []
    seen: set[str] = set()
    for index, row in df.iterrows():
        raw = row.get(text_col, "")
        text = "" if pd.isna(raw) else str(raw).strip()
        if len(text) < 3:
            continue
        source = (source_override or _first_value(row, SOURCE_COLUMNS, "other")).lower()
        if source not in {"review", "reddit", "survey", "interview", "csv", "other"}:
            source = "other"
        record_id = _first_value(row, ("record_id", "id", "review_id"), "") or stable_id(text, source, int(index))
        if record_id in seen:
            continue
        seen.add(record_id)
        kwargs: dict[str, Any] = {
            "record_id": record_id[:160], "text": text[:12000], "source": source,
            "product_category": _first_value(row, CATEGORY_COLUMNS, "unspecified"),
            "language": _first_value(row, ("language",), "en"),
            "source_url": _first_value(row, ("source_url", "url", "link"), "") or None,
            "is_synthetic": _first_value(row, ("is_synthetic",), "false").lower() in {"true", "1", "yes"},
        }
        date_value = _first_value(row, DATE_COLUMNS)
        if date_value:
            parsed = pd.to_datetime(date_value, utc=True, errors="coerce")
            if not pd.isna(parsed):
                kwargs["collected_at"] = parsed.to_pydatetime()
        records.append(FeedbackRecord(**kwargs))
    return records


def _decode_text(data: bytes) -> str:
    return data.decode("utf-8-sig", errors="replace")


def extract_file(name: str, data: bytes) -> tuple[str, pd.DataFrame | None]:
    """Return extracted text and, for tabular files, a dataframe."""
    suffix = name.lower().rsplit(".", 1)[-1] if "." in name else ""
    if suffix == "csv":
        df = pd.read_csv(io.BytesIO(data))
        return "", df
    if suffix in {"xlsx", "xls"}:
        df = pd.read_excel(io.BytesIO(data))
        return "", df
    if suffix == "txt":
        return _decode_text(data), None
    if suffix == "docx":
        from docx import Document
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))
        return "\n".join(paragraphs), None
    if suffix == "pdf":
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages), None
    raise ValueError(f"Unsupported file type: .{suffix or 'unknown'}. Upload CSV, XLSX, PDF, DOCX or TXT.")


def split_feedback(text: str) -> list[str]:
    """Conservative paragraph/list segmentation for the no-AI fallback."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    chunks: list[str] = []
    for block in re.split(r"\n\s*\n+", cleaned):
        block = block.strip()
        if not block:
            continue
        lines = [re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip()
                 for line in block.splitlines()]
        lines = [line for line in lines if len(line) >= 12]
        if len(lines) > 1:
            chunks.extend(lines)
        elif lines:
            # Avoid splitting ordinary prose into sentence fragments.
            chunks.append(lines[0])
    return [chunk[:12000] for chunk in chunks if len(chunk) >= 12]


def structure_unstructured_text(text: str, filename: str, use_openai: bool = True) -> tuple[pd.DataFrame, str]:
    """Extract candidate feedback units and attach transparent provenance."""
    if not text.strip():
        return pd.DataFrame(columns=["text", "source", "product_category", "source_file",
                                     "extraction_status", "review_required"]), "No extractable text found."
    units: list[str] = []
    method = "paragraph segmentation"
    if use_openai and os.getenv("OPENAI_API_KEY"):
        try:
            from openai import OpenAI
            # Keep requests bounded; do not send an unlimited document to the model.
            excerpt = text[:60000]
            prompt = (
                "Extract distinct skincare customer feedback items from this document. "
                "A feedback item can be a review, survey answer, interview statement, or customer complaint. "
                "Do not invent, paraphrase, summarise, or merge separate customers. Exclude headings, "
                "instructions, analyst commentary and unrelated boilerplate. If the document is one "
                "continuous customer statement, return it as one item. Return JSON only as "
                '{"items":[{"text":"exact verbatim excerpt","source":"review|survey|interview|other",'
                '"product_category":"category or unspecified"}]}. '
                "Document text:\n" + excerpt
            )
            response = OpenAI().chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
                messages=[{"role":"system","content":"You extract verbatim customer research data. Never fabricate customer evidence."},
                          {"role":"user","content":prompt}],
                response_format={"type":"json_object"}, temperature=0)
            payload = json.loads(response.choices[0].message.content or "{}")
            for item in payload.get("items", []):
                candidate = str(item.get("text", "")).strip()
                if len(candidate) >= 12 and candidate in excerpt:
                    units.append(candidate)
            if units:
                method = "AI extraction (verbatim excerpts)"
        except Exception:
            units = []
    if not units:
        units = split_feedback(text)
    rows = []
    for i, item in enumerate(units):
        rows.append({
            "text": item, "source": "other", "product_category": "unspecified",
            "source_file": filename, "extraction_status": method,
            "review_required": True,
        })
    return pd.DataFrame(rows), method


def prepare_uploaded_file(name: str, data: bytes, use_openai: bool = True) -> tuple[pd.DataFrame, str]:
    extracted, dataframe = extract_file(name, data)
    if dataframe is not None:
        records = records_from_dataframe(dataframe)
        rows = [{
            "text": r.text, "source": r.source, "product_category": r.product_category,
            "record_id": r.record_id, "collected_at": r.collected_at.isoformat(),
            "source_url": r.source_url or "", "source_file": name,
            "extraction_status": "tabular import", "review_required": False,
        } for r in records]
        return pd.DataFrame(rows), "Tabular import"
    return structure_unstructured_text(extracted, name, use_openai=use_openai)
