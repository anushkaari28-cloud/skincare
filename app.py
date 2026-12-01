import os
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from skincare_engine.ingestion import records_from_dataframe, load_csv
from skincare_engine.analysis import analyse_records, sentiment_counts
from skincare_engine.opportunities import discover_opportunities
from skincare_engine.reporting import build_markdown_report
from skincare_engine.semantic import similarity_search, cluster_texts
from skincare_engine.trends import monthly_theme_counts, theme_momentum
from skincare_engine.storage import save_feedback, load_feedback

load_dotenv()
st.set_page_config(page_title="Skincare Research Engine", page_icon="🧴", layout="wide")
st.title("🧴 AI Skincare Customer Research Engine")
st.caption("Evidence-led customer intelligence · Findings are research signals, not medical advice or validated demand.")

sample = Path("data/sample_feedback.csv")
with st.sidebar:
    st.header("Research workspace")
    uploaded = st.file_uploader("Upload feedback CSV", type=["csv"])
    use_ai = st.toggle("Use OpenAI analysis", value=bool(os.getenv("OPENAI_API_KEY")))
    include_saved = st.toggle("Include previously saved feedback", value=False)
    persist_upload = st.toggle("Enable saving uploaded feedback", value=False)
    st.caption("Only upload data you are authorised to process. AI analysis sends text to your configured OpenAI API.")

try:
    if uploaded:
        records = records_from_dataframe(pd.read_csv(uploaded))
    elif sample.exists():
        records = load_csv(sample)
        st.info("Showing clearly labelled synthetic demonstration feedback. Upload your own data to begin research.")
    else:
        records = []

    if include_saved:
        saved = load_feedback()
        known = {record.record_id for record in records}
        records.extend(record for record in saved if record.record_id not in known)

    if uploaded and persist_upload:
        if st.sidebar.button("Save uploaded feedback to database"):
            real_records = [record for record in records if not record.is_synthetic]
            inserted = save_feedback(real_records)
            st.sidebar.success(f"Saved {inserted} new records. Existing IDs were not overwritten.")

    insights = analyse_records(records, use_openai=use_ai)
    opportunities = discover_opportunities(records, insights)
except Exception as exc:
    st.error(f"Could not process feedback: {exc}")
    st.stop()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Feedback analysed", len(records))
c2.metric("Negative / mixed", sum(item.sentiment in {"negative", "mixed"} for item in insights))
c3.metric("Recurring needs", len({need for item in insights for need in item.needs}))
c4.metric("Opportunity hypotheses", len(opportunities))
st.divider()

left, right = st.columns(2)
with left:
    st.subheader("Sentiment distribution")
    counts = sentiment_counts(insights)
    if counts:
        st.plotly_chart(px.pie(names=list(counts), values=list(counts.values()), hole=.55), use_container_width=True)
    else:
        st.info("No feedback to analyse yet.")
with right:
    st.subheader("Most common complaints")
    complaints = pd.Series([theme for item in insights for theme in item.complaints]).value_counts().head(8)
    if not complaints.empty:
        st.plotly_chart(px.bar(x=complaints.values, y=complaints.index, orientation="h"), use_container_width=True)
    else:
        st.info("No complaint themes detected.")

st.subheader("Customer needs and buying motivations")
needs = sorted({value for item in insights for value in item.needs})
motivations = sorted({value for item in insights for value in item.motivations})
st.write("**Needs:** " + (", ".join(needs) if needs else "No recurring needs detected yet."))
st.write("**Motivations:** " + (", ".join(motivations) if motivations else "Not explicitly identified in this dataset."))

st.subheader("Emerging themes over time")
trend_rows = monthly_theme_counts(records, insights)
momentum = theme_momentum(trend_rows)
if trend_rows:
    trend_df = pd.DataFrame(trend_rows)
    st.plotly_chart(px.line(trend_df, x="month", y="mentions", color="theme", markers=True,
                            title="Monthly mentions by theme"), use_container_width=True)
    momentum_df = pd.DataFrame(momentum)
    st.dataframe(momentum_df, use_container_width=True, hide_index=True)
    st.caption("Direction compares the latest two months in which each theme appeared. It is descriptive feedback volume, not market growth.")
else:
    st.info("Add feedback with collection dates to see theme trends.")

st.subheader("Product opportunity hypotheses")
if opportunities:
    for opportunity in opportunities:
        with st.expander(f"{opportunity.opportunity_name} · research priority {opportunity.priority_score}/100"):
            st.write(opportunity.customer_problem)
            st.write(f"**Evidence:** {opportunity.evidence_count} records across {opportunity.source_count} source types")
            st.write("**Source mix:** " + ", ".join(opportunity.source_mix))
            st.write("**Evidence IDs:** " + ", ".join(opportunity.supporting_record_ids))
            st.write("**Evidence excerpts:**")
            for quote in opportunity.supporting_evidence:
                st.markdown(f"> {quote}")
            st.write("**Target segment:** " + opportunity.target_segment)
            st.write("**Differentiation hypothesis:** " + opportunity.differentiation_hypothesis)
            st.write("**Validation plan:** " + "; ".join(opportunity.validation_research))
            st.caption(f"Confidence: {opportunity.confidence} · Status: unvalidated · First seen: {opportunity.first_seen} · Last seen: {opportunity.last_seen}")
else:
    st.info("At least two distinct feedback records sharing a theme are required to create an opportunity hypothesis.")

st.subheader("Semantic feedback search")
query = st.text_input("Search feedback by phrase or related terms")
if query:
    hits = similarity_search(query, [record.text for record in records])
    if hits:
        for index, score in hits:
            st.write(f"**{records[index].record_id}** · similarity {score:.2f} · {records[index].source}")
            st.write(records[index].text)
    else:
        st.info("No searchable terms were found. Try a more descriptive phrase.")

st.subheader("Feedback theme clusters")
if len(records) >= 2:
    labels = cluster_texts([record.text for record in records])
    cluster_df = pd.DataFrame([
        {"cluster": f"Cluster {label + 1}", "record_id": record.record_id,
         "source": record.source, "text": record.text}
        for record, label in zip(records, labels)
    ])
    st.dataframe(cluster_df, use_container_width=True, hide_index=True)

st.subheader("Original customer feedback")
search = st.text_input("Filter original feedback")
filtered = [record for record in records if search.lower() in record.text.lower()] if search else records
table = pd.DataFrame([
    {"record_id": record.record_id, "source": record.source, "category": record.product_category,
     "collected_at": record.collected_at.isoformat(), "synthetic": record.is_synthetic,
     "text": record.text}
    for record in filtered
])
st.dataframe(table, use_container_width=True, hide_index=True)

if records:
    report = build_markdown_report(records, insights, opportunities)
    st.download_button("Download research report (.md)", report, "skincare_research_report.md")
    st.download_button("Download feedback data (.csv)", table.to_csv(index=False),
                       "skincare_feedback.csv", "text/csv")
