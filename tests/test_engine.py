import pandas as pd
import pytest
from skincare_engine.ingestion import records_from_dataframe
from skincare_engine.analysis import keyword_analysis, sentiment_counts
from skincare_engine.opportunities import discover_opportunities
from skincare_engine.models import FeedbackRecord
from skincare_engine.semantic import similarity_search, cluster_texts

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

def test_opportunities_require_repeated_evidence_and_deduplicate_records():
    records = [
        FeedbackRecord(record_id="x1", text="The sunscreen leaves a white cast.", source="review"),
        FeedbackRecord(record_id="x2", text="The sunscreen leaves a white cast.", source="survey"),
    ]
    insights = [keyword_analysis(record) for record in records]
    # Repeated labels within a single insight must not inflate evidence counts.
    insights[0].pain_points.append(insights[0].needs[0])
    opportunities = discover_opportunities(records, insights)
    assert opportunities
    target = next(item for item in opportunities if item.desired_characteristics == ["transparent sunscreen finish"])
    assert target.evidence_count == 2
    assert target.source_count == 2
    assert target.validation_status == "unvalidated"

def test_opportunity_not_created_from_one_record():
    record = FeedbackRecord(record_id="x1", text="This sunscreen leaves a white cast.")
    assert discover_opportunities([record], [keyword_analysis(record)]) == []

def test_sentiment_counts():
    record = FeedbackRecord(record_id="x", text="I hate this greasy moisturiser.")
    assert sentiment_counts([keyword_analysis(record)]) == {"negative": 1}

def test_semantic_helpers_handle_empty_vocabulary():
    assert similarity_search("the and", ["the and", "a an"]) == []
    assert cluster_texts(["the and", "a an"]) == [0, 0]


def test_smart_ingestion_detects_common_feedback_column():
    from skincare_engine.smart_ingestion import records_from_dataframe
    frame = pd.DataFrame([{"Review": "This moisturiser feels lightweight and hydrating.", "Product": "Moisturiser"}])
    records = records_from_dataframe(frame)
    assert len(records) == 1
    assert "lightweight" in records[0].text
    assert records[0].product_category == "Moisturiser"

def test_unstructured_text_segmentation_keeps_customer_quotes():
    from skincare_engine.smart_ingestion import structure_unstructured_text
    frame, method = structure_unstructured_text(
        "Customer one: I need a gentle cleanser for sensitive skin.\\n\\nCustomer two: This sunscreen leaves a white cast.",
        "interviews.txt", use_openai=False)
    assert len(frame) == 2
    assert frame.iloc[0]["source_file"] == "interviews.txt"
    assert frame.iloc[0]["review_required"] is True
    assert "paragraph" in method

def test_unknown_file_type_is_rejected():
    from skincare_engine.smart_ingestion import extract_file
    with pytest.raises(ValueError):
        extract_file("feedback.zip", b"not a supported file")
