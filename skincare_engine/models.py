from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field, field_validator

Source = Literal["review", "reddit", "survey", "interview", "csv", "other"]

class FeedbackRecord(BaseModel):
    record_id: str = Field(min_length=1, max_length=160)
    text: str = Field(min_length=3, max_length=12000)
    source: Source = "other"
    source_url: str | None = None
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    product_category: str = "unspecified"
    language: str = "en"
    is_synthetic: bool = False

    @field_validator("text")
    @classmethod
    def non_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Feedback text cannot be blank")
        return value

class FeedbackInsight(BaseModel):
    record_id: str
    sentiment: Literal["positive", "negative", "neutral", "mixed"] = "neutral"
    pain_points: list[str] = Field(default_factory=list)
    needs: list[str] = Field(default_factory=list)
    motivations: list[str] = Field(default_factory=list)
    buying_triggers: list[str] = Field(default_factory=list)
    complaints: list[str] = Field(default_factory=list)
    desired_attributes: list[str] = Field(default_factory=list)
    objections: list[str] = Field(default_factory=list)
    trends: list[str] = Field(default_factory=list)
    customer_segment: str = "unclassified"
    unmet_needs: list[str] = Field(default_factory=list)
    skincare_category: str = "other"
    evidence_quote: str = ""
    analysis_method: Literal["openai", "keyword_fallback"] = "keyword_fallback"

class ProductOpportunity(BaseModel):
    opportunity_name: str
    customer_problem: str
    supporting_record_ids: list[str]
    supporting_evidence: list[str]
    target_segment: str
    desired_characteristics: list[str]
    existing_alternatives: list[str]
    differentiation_hypothesis: str
    validation_research: list[str]
    confidence: Literal["low", "medium", "high"]
    validation_status: Literal["unvalidated"] = "unvalidated"
    priority_score: float = Field(ge=0, le=100)
    evidence_count: int = Field(ge=0)
    source_count: int = Field(ge=0)
    source_mix: list[str] = Field(default_factory=list)
    first_seen: datetime | None = None
    last_seen: datetime | None = None
