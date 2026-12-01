from collections import Counter
from .models import FeedbackRecord, FeedbackInsight, ProductOpportunity

def build_markdown_report(records: list[FeedbackRecord], insights: list[FeedbackInsight],
                          opportunities: list[ProductOpportunity]) -> str:
    counts = Counter(i.sentiment for i in insights)
    lines = ["# Skincare Customer Research Report", "",
      f"- Feedback records analysed: **{len(records)}**",
      f"- Synthetic records: **{sum(r.is_synthetic for r in records)}**",
      f"- AI analyses: **{sum(i.analysis_method == 'openai' for i in insights)}**", "",
      "## Sentiment distribution", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(counts.items())]
    lines += ["", "## Product opportunity hypotheses", ""]
    if not opportunities:
        lines.append("No repeated themes met the minimum evidence threshold yet.")
    for op in opportunities:
        lines += [f"### {op.opportunity_name}", op.customer_problem,
          f"- Priority indicator: {op.priority_score}/100 (frequency-based, not market size)",
          f"- Confidence: {op.confidence}; status: {op.validation_status}",
          f"- Evidence record IDs: {', '.join(op.supporting_record_ids)}",
          f"- Differentiation hypothesis: {op.differentiation_hypothesis}", ""]
    lines += ["## Evidence and interpretation", "",
      "Themes are model-assisted interpretations. Quotes and record IDs refer to source feedback. "
      "Opportunity statements are unvalidated hypotheses and require primary and market research."]
    return "\n".join(lines)
