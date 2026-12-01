from datetime import datetime, timezone
from skincare_engine.models import FeedbackRecord, FeedbackInsight
from skincare_engine.trends import monthly_theme_counts, theme_momentum

def test_monthly_theme_counts_and_momentum():
    records = [
        FeedbackRecord(record_id="a", text="Feedback about texture", collected_at=datetime(2026, 9, 2, tzinfo=timezone.utc)),
        FeedbackRecord(record_id="b", text="Feedback about texture", collected_at=datetime(2026, 10, 2, tzinfo=timezone.utc)),
        FeedbackRecord(record_id="c", text="Feedback about texture", collected_at=datetime(2026, 10, 3, tzinfo=timezone.utc)),
    ]
    insights = [FeedbackInsight(record_id=r.record_id, needs=["lightweight texture"]) for r in records]
    rows = monthly_theme_counts(records, insights)
    assert rows == [
        {"month":"2026-09","theme":"lightweight texture","mentions":1},
        {"month":"2026-10","theme":"lightweight texture","mentions":2},
    ]
    momentum = theme_momentum(rows)
    assert momentum[0]["direction"] == "rising"
    assert momentum[0]["change_percent"] == 100.0

def test_one_month_is_not_called_a_trend():
    rows = [{"month":"2026-10","theme":"hydration","mentions":4}]
    assert theme_momentum(rows)[0]["direction"] == "insufficient history"
