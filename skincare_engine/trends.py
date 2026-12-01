"""Time-bucketed customer theme analysis with conservative trend labels."""
from collections import Counter, defaultdict
from .models import FeedbackRecord, FeedbackInsight

def monthly_theme_counts(records: list[FeedbackRecord], insights: list[FeedbackInsight]) -> list[dict]:
    by_id = {record.record_id: record for record in records}
    counts: Counter[tuple[str, str]] = Counter()
    for insight in insights:
        record = by_id.get(insight.record_id)
        if record is None:
            continue
        month = record.collected_at.strftime("%Y-%m")
        themes = set(insight.pain_points + insight.needs + insight.unmet_needs + insight.complaints + insight.trends)
        for theme in themes:
            normalised = theme.strip().lower()
            if normalised:
                counts[(month, normalised)] += 1
    return [
        {"month": month, "theme": theme, "mentions": mentions}
        for (month, theme), mentions in sorted(counts.items())
    ]

def theme_momentum(rows: list[dict]) -> list[dict]:
    """Compare each theme's latest observed month with its previous observed month.

    A direction is reported only when the theme appears in at least two distinct
    months. Percent changes are descriptive counts, not market-growth estimates.
    """
    by_theme: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for row in rows:
        by_theme[row["theme"]].append((row["month"], int(row["mentions"])))
    output = []
    for theme, observations in by_theme.items():
        observations.sort()
        if len(observations) < 2:
            direction, change = "insufficient history", None
        else:
            previous, current = observations[-2][1], observations[-1][1]
            if previous == 0:
                direction, change = "newly observed", None
            else:
                change = round((current - previous) / previous * 100, 1)
                direction = "rising" if change > 0 else "falling" if change < 0 else "stable"
        output.append({"theme": theme, "latest_month": observations[-1][0],
                       "latest_mentions": observations[-1][1],
                       "direction": direction, "change_percent": change,
                       "months_observed": len(observations)})
    return sorted(output, key=lambda row: (row["latest_mentions"], row["theme"]), reverse=True)
