import json
import os
from collections import Counter
from .models import FeedbackRecord, FeedbackInsight

CATEGORY_TERMS = {
 "acne care": ["acne", "breakout", "pimple", "blemish"],
 "cleansers": ["cleanser", "cleansing", "face wash"],
 "moisturisers": ["moistur", "dry skin", "hydration"],
 "serums": ["serum", "niacinamide", "vitamin c"],
 "sunscreen": ["sunscreen", "spf", "white cast", "sun protection"],
 "anti-ageing": ["wrinkle", "fine line", "aging", "ageing"],
 "sensitive skin": ["sensitive", "stinging", "irritation", "redness"],
 "pigmentation": ["dark spot", "hyperpigmentation", "pigmentation", "uneven tone"],
 "skin barrier": ["skin barrier", "barrier", "over-exfoliat"]
}
THEMES = {
 "irritation": ["irritation", "stinging", "burning", "redness", "reaction"],
 "breakouts": ["breakout", "acne", "pimple", "blemish"],
 "dryness": ["dry", "flaky", "tight", "dehydrated"],
 "price": ["expensive", "price", "cost", "afford"],
 "texture": ["greasy", "sticky", "heavy", "pilling", "texture"],
 "white cast": ["white cast", "chalky"],
 "sensitivity": ["sensitive", "reactive", "fragrance"]
}

def _matches(text: str, terms: list[str]) -> bool:
    return any(term in text.lower() for term in terms)

def keyword_analysis(record: FeedbackRecord) -> FeedbackInsight:
    text = record.text.lower()
    complaints = [name for name, terms in THEMES.items() if _matches(text, terms)]
    category = next((name for name, terms in CATEGORY_TERMS.items() if _matches(text, terms)), "other")
    positive = any(w in text for w in ["love", "great", "works well", "helped", "excellent"])
    negative = bool(complaints) or any(w in text for w in ["hate", "disappointed", "doesn't work", "waste"])
    sentiment = "mixed" if positive and negative else "negative" if negative else "positive" if positive else "neutral"
    mapping = {"irritation":"gentle, low-irritation formulation", "dryness":"long-lasting hydration",
               "price":"accessible pricing", "texture":"lightweight, comfortable texture",
               "white cast":"transparent sunscreen finish", "breakouts":"non-comedogenic acne support",
               "sensitivity":"fragrance-free sensitive-skin suitability"}
    needs = [mapping[x] for x in complaints if x in mapping]
    return FeedbackInsight(record_id=record.record_id, sentiment=sentiment,
        pain_points=complaints, needs=needs, complaints=complaints,
        desired_attributes=needs, unmet_needs=needs, skincare_category=category,
        customer_segment="sensitive-skin concern" if "sensitivity" in complaints or "irritation" in complaints else "general skincare customer",
        evidence_quote=record.text[:280], analysis_method="keyword_fallback")

def analyse_record(record: FeedbackRecord, use_openai: bool = True) -> FeedbackInsight:
    if use_openai and os.getenv("OPENAI_API_KEY"):
        try:
            from openai import OpenAI
            client = OpenAI()
            prompt = (
                "Analyse the customer feedback below and return JSON matching the insight schema. "
                "Use only claims supported by the text. Use concise lists; do not infer demographics, "
                "skin type, diagnoses, efficacy, or causes unless explicitly stated. "
                "evidence_quote must be an exact substring copied from the feedback. "
                "Do not invent buying motivations or trends. Feedback:\n" + record.text
            )
            response = client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
                messages=[{"role":"system","content":"You are a rigorous customer research analyst. Separate observation from inference."},
                          {"role":"user","content":prompt}],
                response_format={"type":"json_object"}, temperature=0)
            data = json.loads(response.choices[0].message.content or "{}")
            data["record_id"] = record.record_id
            data["analysis_method"] = "openai"
            insight = FeedbackInsight.model_validate(data)
            if not insight.evidence_quote or insight.evidence_quote not in record.text:
                insight.evidence_quote = record.text[:280]
            return insight
        except Exception:
            # Local analysis remains available if the external service is unavailable.
            pass
    return keyword_analysis(record)

def analyse_records(records: list[FeedbackRecord], use_openai: bool = True) -> list[FeedbackInsight]:
    return [analyse_record(record, use_openai=use_openai) for record in records]

def sentiment_counts(insights: list[FeedbackInsight]) -> dict[str, int]:
    return dict(Counter(insight.sentiment for insight in insights))
