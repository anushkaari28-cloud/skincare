from collections import Counter
from .models import FeedbackRecord, FeedbackInsight, ProductOpportunity

def build_markdown_report(records: list[FeedbackRecord], insights: list[FeedbackInsight],
                          opportunities: list[ProductOpportunity]) -> str:
    counts = Counter(insight.sentiment for insight in insights)
    lines = [
        "# Skincare Customer Research Report", "",
        f"- Feedback records analysed: **{len(records)}**",
        f"- Synthetic records: **{sum(record.is_synthetic for record in records)}**",
        f"- AI analyses: **{sum(insight.analysis_method == 'openai' for insight in insights)}**", "",
        "## Sentiment distribution", ""
    ]
    lines += [f"- {name}: {count}" for name, count in sorted(counts.items())]
    lines += ["", "## Product opportunity hypotheses", ""]
    if not opportunities:
        lines.append("No repeated themes met the minimum evidence threshold yet.")
    for opportunity in opportunities:
        lines += [
            f"### {opportunity.opportunity_name}",
            opportunity.customer_problem,
            f"- Research priority: {opportunity.priority_score}/100 (within-dataset signal, not market size)",
            f"- Evidence: {opportunity.evidence_count} distinct records across {opportunity.source_count} source types",
            f"- Source mix: {', '.join(opportunity.source_mix)}",
            f"- Confidence: {opportunity.confidence}; status: {opportunity.validation_status}",
            f"- Evidence record IDs: {', '.join(opportunity.supporting_record_ids)}",
            f"- First / last seen: {opportunity.first_seen} / {opportunity.last_seen}",
            f"- Differentiation hypothesis: {opportunity.differentiation_hypothesis}",
            "", "Evidence excerpts:"
        ]
        lines += [f"> {quote}" for quote in opportunity.supporting_evidence]
        lines.append("")
    lines += [
        "## Evidence and interpretation", "",
        "Themes are model-assisted interpretations. Evidence excerpts are copied from the source feedback.",
        "Opportunity statements are unvalidated hypotheses and require primary and market research.",
        "Synthetic demonstration feedback must not be presented as real customer research."
    ]
    return "\n".join(lines)
