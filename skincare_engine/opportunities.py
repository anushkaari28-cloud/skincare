from collections import defaultdict
from .models import FeedbackRecord, FeedbackInsight, ProductOpportunity

def discover_opportunities(records: list[FeedbackRecord], insights: list[FeedbackInsight]) -> list[ProductOpportunity]:
    """Create evidence-linked hypotheses from repeated themes.

    Each feedback record contributes at most once to a theme. Scores combine
    within-dataset prevalence and source diversity; they are not market sizing.
    """
    by_id = {record.record_id: record for record in records}
    grouped: dict[str, dict[str, tuple[FeedbackRecord, FeedbackInsight]]] = defaultdict(dict)
    for insight in insights:
        record = by_id.get(insight.record_id)
        if record is None:
            continue
        themes = set(insight.unmet_needs + insight.needs + insight.complaints + insight.pain_points)
        for theme in themes:
            normalised = " ".join(theme.strip().lower().split())
            if normalised:
                grouped[normalised][record.record_id] = (record, insight)

    results = []
    for need, evidence_map in grouped.items():
        evidence = list(evidence_map.values())
        if len(evidence) < 2:
            continue
        evidence_records = [record for record, _ in evidence]
        source_mix = sorted({record.source for record in evidence_records})
        prevalence = len(evidence_records) / max(1, len(records))
        diversity_bonus = min(1.0, len(source_mix) / 3)
        score = min(100.0, round(75 * prevalence + 25 * diversity_bonus, 1))
        ids = [record.record_id for record in evidence_records]
        quotes = [record.text[:240] for record in evidence_records[:5]]
        dates = [record.collected_at for record in evidence_records]
        results.append(ProductOpportunity(
            opportunity_name=f"Explore {need.title()} Solutions",
            customer_problem=f"Customers repeatedly mention {need}.",
            supporting_record_ids=ids,
            supporting_evidence=quotes,
            target_segment="; ".join(sorted({insight.customer_segment for _, insight in evidence})),
            desired_characteristics=[need],
            existing_alternatives=["Competitor and substitute research is required; alternatives have not yet been verified."],
            differentiation_hypothesis=f"A product optimised for {need} may address a recurring frustration; this is an unvalidated hypothesis.",
            validation_research=[
                "Conduct 10–15 follow-up interviews with affected customers",
                "Test concept preference and willingness to pay against existing alternatives",
                "Review competitor formulas, claims, pricing and verified reviews",
                "Test the concept with customers from more than one acquisition channel"
            ],
            confidence="medium" if len(evidence_records) >= 5 and len(source_mix) >= 2 else "low",
            priority_score=score,
            evidence_count=len(evidence_records),
            source_count=len(source_mix),
            source_mix=source_mix,
            first_seen=min(dates),
            last_seen=max(dates)
        ))
    return sorted(results, key=lambda item: (item.priority_score, item.evidence_count), reverse=True)
