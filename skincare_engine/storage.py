"""Optional SQLAlchemy persistence; SQLite by default, PostgreSQL via DATABASE_URL."""
import os
from datetime import datetime
from sqlalchemy import Boolean, DateTime, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from .models import FeedbackRecord

class Base(DeclarativeBase):
    pass

class FeedbackRow(Base):
    __tablename__ = "feedback"
    record_id: Mapped[str] = mapped_column(String(160), primary_key=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    source_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    product_category: Mapped[str] = mapped_column(String(100), nullable=False)
    language: Mapped[str] = mapped_column(String(16), nullable=False)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

def make_session_factory(database_url: str | None = None):
    url = database_url or os.getenv("DATABASE_URL") or "sqlite:///./skincare_research.db"
    kwargs = {"check_same_thread": False} if url.startswith("sqlite") else {}
    engine = create_engine(url, pool_pre_ping=True, connect_args=kwargs)
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)

def save_feedback(records: list[FeedbackRecord], database_url: str | None = None) -> int:
    """Insert new feedback records without overwriting existing IDs."""
    factory = make_session_factory(database_url)
    inserted = 0
    with factory() as session:
        for record in records:
            if session.get(FeedbackRow, record.record_id) is not None:
                continue
            session.add(FeedbackRow(
                record_id=record.record_id, text=record.text, source=record.source,
                source_url=record.source_url, collected_at=record.collected_at,
                product_category=record.product_category, language=record.language,
                is_synthetic=record.is_synthetic))
            inserted += 1
        session.commit()
    return inserted

def load_feedback(database_url: str | None = None) -> list[FeedbackRecord]:
    factory = make_session_factory(database_url)
    with factory() as session:
        rows = session.scalars(select(FeedbackRow).order_by(FeedbackRow.collected_at)).all()
        return [FeedbackRecord(record_id=row.record_id, text=row.text, source=row.source,
            source_url=row.source_url, collected_at=row.collected_at,
            product_category=row.product_category, language=row.language,
            is_synthetic=row.is_synthetic) for row in rows]
