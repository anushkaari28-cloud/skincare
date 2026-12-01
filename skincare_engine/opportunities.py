from collections import defaultdict
from .models import FeedbackRecord, FeedbackInsight, ProductOpportunity

def discover_opportunities(records: list[FeedbackRecord], insights: list[FeedbackInsight]) -> list[ProductOpportunity]:
    by_id = {r.record_id: r for r in records}
    grouped: dict[str, list[tuple[FeedbackRecord, FeedbackInsight]]] = defaultdict(list)
    for insight in insights:
        for need in set(insight.unmet_needs + insight.needs + insight.complaints):
            if need:
                grouped[need].append((by_id[insight.record_id], insight))
    results = []
    for need, evidence in grouped.items():
        if len(evidence) < 2:
            continue
        ids = [r.record_id for r, _ in evidence]
        quotes = [r.text[:240] for r, _ in evidence[:5]]
        results.append(ProductOpportunity(
            opportunity_name=f"Explore {need.title()} Solutions",
            customer_problem=f"Customers repeatedly mention {need}.",
            supporting_record_ids=ids, supporting_evidence=quotes,
            target_segment="; ".join(sorted({i.customer_segment for _, i in evidence})),
            desired_characteristics=[need],
            existing_alternatives=["Current products mentioned by respondents (requires competitor research)"],
            differentiation_hypothesis=f"A product optimised for {need} may address a recurring frustration; this is a hypothesis, not a validated advantage.",
            validation_research=["Conduct 10–15 follow-up interviews with affected customers",
                "Test concept and willingness to pay against existing alternatives",
                "Review competitor formulas, claims, pricing and verified reviews"],
            confidence="medium" if len(evidence) >= 5 else "low",
            priority_score=min(100, round(len(evidence) / max(1, len(records)) * 100, 1))))
    return sorted(results, key=lambda x: (x.priority_score, len(x.supporting_record_ids)), reverse=True)
