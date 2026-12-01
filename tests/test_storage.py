from skincare_engine.models import FeedbackRecord
from skincare_engine.storage import save_feedback, load_feedback

def test_sqlite_round_trip_and_idempotency(tmp_path):
    db = f"sqlite:///{tmp_path / 'test.db'}"
    record = FeedbackRecord(record_id="persist-1", text="A gentle cleanser feels comfortable.")
    assert save_feedback([record], db) == 1
    assert save_feedback([record], db) == 0
    loaded = load_feedback(db)
    assert len(loaded) == 1
    assert loaded[0].text == record.text
