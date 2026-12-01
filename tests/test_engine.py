import pandas as pd
import pytest
from skincare_engine.ingestion import records_from_dataframe
from skincare_engine.analysis import keyword_analysis, sentiment_counts
from skincare_engine.opportunities import discover_opportunities
from skincare_engine.models import FeedbackRecord, FeedbackInsight

def test_ingestion_preserves_provenance():
    df = pd.DataFrame([{"record_id":"x1","text":"Gentle cleanser works well","source":"review",
                        "source_url":"https://example.com/review","is_synthetic":True}])
    records = records_from_dataframe(df)
    assert len(records) == 1
    assert records[0].record_id == "x1"
    assert records[0].source_url == "https://example.com/review"
    assert records[0].is_synthetic is True

def test_missing_text_column_rejected():
    with pytest.raises(ValueError):
        records_from_dataframe(pd.DataFrame([{"review":"hello"}]))

def test_blank_record_rejected():
    with pytest.raises(ValueError):
        FeedbackRecord(record_id="x", text="  ")

def test_keyword_analysis_grounded_quote():
    record = FeedbackRecord(record_id="x", text="This sunscreen leaves a white cast.")
    result = keyword_analysis(record)
    assert result.record_id == "x"
    assert result.evidence_quote in record.text
    assert "white cast" in result.complaints

def test_opportunities_require_repeated_evidence():
    records = [FeedbackRecord(record_id=f"x{i}", text="The sunscreen leaves a white cast.") for i in range(2)]
    insights = [keyword_analysis(r) for r in records]
    opportunities = discover_opportunities(records, insights)
    assert opportunities
    assert all(o.validation_status == "unvalidated" for o in opportunities)

def test_sentiment_counts():
    records = [FeedbackRecord(record_id="x", text="I hate this greasy moisturiser.")]
    assert sentiment_counts([keyword_analysis(records[0])]) == {"negative": 1}
