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

load_dotenv()
st.set_page_config(page_title="Skincare Research Engine", page_icon="🧴", layout="wide")
st.title("🧴 AI Skincare Customer Research Engine")
st.caption("Evidence-led customer intelligence · AI insights are hypotheses, not customer quotes.")
sample = Path("data/sample_feedback.csv")
with st.sidebar:
    st.header("Research workspace")
    uploaded = st.file_uploader("Upload feedback CSV", type=["csv"])
    use_ai = st.toggle("Use OpenAI analysis", value=bool(os.getenv("OPENAI_API_KEY")))
    st.caption("Only upload data you are authorised to process.")
try:
    if uploaded:
        df = pd.read_csv(uploaded)
        records = records_from_dataframe(df)
    elif sample.exists():
        records = load_csv(sample)
        st.info("Showing clearly labelled synthetic demonstration feedback. Upload your own CSV to analyse it.")
    else:
        records = []
    insights = analyse_records(records, use_openai=use_ai)
    opportunities = discover_opportunities(records, insights)
except Exception as exc:
    st.error(f"Could not process feedback: {exc}")
    st.stop()

c1,c2,c3,c4 = st.columns(4)
c1.metric("Feedback analysed", len(records))
c2.metric("Negative / mixed", sum(i.sentiment in {"negative","mixed"} for i in insights))
c3.metric("Recurring needs", len({n for i in insights for n in i.needs}))
c4.metric("Opportunity hypotheses", len(opportunities))
st.divider()
left,right = st.columns(2)
with left:
    st.subheader("Sentiment distribution")
    counts = sentiment_counts(insights)
    if counts:
        st.plotly_chart(px.pie(names=list(counts), values=list(counts.values()), hole=.55), use_container_width=True)
with right:
    st.subheader("Most common complaints")
    complaints = pd.Series([x for i in insights for x in i.complaints]).value_counts().head(8)
    if not complaints.empty:
        st.plotly_chart(px.bar(x=complaints.values, y=complaints.index, orientation="h"), use_container_width=True)
st.subheader("Customer needs and buying motivations")
needs = sorted({x for i in insights for x in i.needs})
motivations = sorted({x for i in insights for x in i.motivations})
st.write("**Needs:** " + (", ".join(needs) if needs else "No recurring needs detected yet."))
st.write("**Motivations:** " + (", ".join(motivations) if motivations else "Not explicitly identified in this dataset."))
st.subheader("Product opportunity hypotheses")
if opportunities:
    for op in opportunities:
        with st.expander(f"{op.opportunity_name} · priority indicator {op.priority_score}/100"):
            st.write(op.customer_problem)
            st.write("**Evidence IDs:** " + ", ".join(op.supporting_record_ids))
            st.write("**Evidence excerpts:**")
            for quote in op.supporting_evidence: st.markdown(f"> {quote}")
            st.write("**Target segment:** " + op.target_segment)
            st.write("**Differentiation hypothesis:** " + op.differentiation_hypothesis)
            st.write("**Validation:** " + "; ".join(op.validation_research))
            st.caption(f"Confidence: {op.confidence} · Unvalidated hypothesis")
else:
    st.info("At least two records sharing a theme are required to create an opportunity hypothesis.")
st.subheader("Semantic feedback search")
query = st.text_input("Search by meaning or phrase")
if query:
    hits = similarity_search(query, [r.text for r in records])
    for idx, score in hits:
        st.write(f"**{records[idx].record_id}** · similarity {score:.2f} · {records[idx].source}")
        st.write(records[idx].text)
st.subheader("Original customer feedback")
search = st.text_input("Filter feedback text")
filtered = [r for r in records if search.lower() in r.text.lower()] if search else records
table = pd.DataFrame([{"record_id":r.record_id,"source":r.source,"category":r.product_category,
    "collected_at":r.collected_at.isoformat(),"synthetic":r.is_synthetic,"text":r.text} for r in filtered])
st.dataframe(table, use_container_width=True, hide_index=True)
if records:
    report = build_markdown_report(records, insights, opportunities)
    st.download_button("Download research report (.md)", report, "skincare_research_report.md")
    st.download_button("Download analysed feedback (.csv)", table.to_csv(index=False),
                       "analysed_feedback.csv", "text/csv")
