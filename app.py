import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from skincare_engine.analysis import analyse_records, sentiment_counts
from skincare_engine.ingestion import load_csv, records_from_dataframe
from skincare_engine.smart_ingestion import prepare_uploaded_file
from skincare_engine.opportunities import discover_opportunities
from skincare_engine.reporting import build_markdown_report
from skincare_engine.semantic import cluster_texts, similarity_search
from skincare_engine.storage import load_feedback, save_feedback
from skincare_engine.trends import monthly_theme_counts, theme_momentum

load_dotenv()
st.set_page_config(
    page_title="Skincare Intelligence Studio",
    page_icon="✳️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""

<style>
:root {
  --ink:#202c26; --muted:#536159; --sage:#526d5b; --sage-pale:#e8eee7;
  --cream:#f7f6f1; --card:#ffffff; --line:#d5dbd2;
}
.stApp, .stApp p, .stApp label, .stApp span, .stApp li,
.stApp [data-testid="stMarkdownContainer"] { color:#26352f; }
.stApp { background:#f7f6f1 !important; }
h1, h2, h3, h4, h5, h6,
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
  color:#202c26 !important;
}
[data-testid="stSidebar"] {
  background:#edf0e9 !important;
  border-right:1px solid #d5dbd2 !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
  background:#ffffff !important;
  border:1px dashed #8da092 !important;
  border-radius:12px !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] * {
  color:#26352f !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {
  background:#526d5b !important;
  color:#ffffff !important;
  border:1px solid #526d5b !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button * {
  color:#ffffff !important;
}
[data-testid="stSidebar"] [data-testid="stToggle"] label,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] .stCaption {
  color:#405047 !important;
}
.hero {
  background:linear-gradient(115deg,#e7eee5 0%,#f6e9e5 100%) !important;
  border:1px solid #d8e0d6 !important;
}
.hero h1 { color:#202c26 !important; }
.hero-copy { color:#45564b !important; }
.eyebrow, .section-kicker { color:#405e4a !important; }
.hero-tag { color:#405e4a !important; background:#ffffff !important; }
.insight-card, [data-testid="stMetric"], [data-testid="stExpander"] {
  background:#ffffff !important;
  border-color:#d9dfd7 !important;
}
.insight-card .label, .small-muted { color:#536159 !important; }
.insight-card .value { color:#202c26 !important; }
div[data-testid="stMetric"] label,
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
  color:#202c26 !important;
}
.stCaption, [data-testid="stCaptionContainer"], .stApp small {
  color:#536159 !important;
}
.stTextInput input, .stTextArea textarea {
  color:#202c26 !important; background:#ffffff !important;
}
.stButton>button, .stDownloadButton>button {
  background:#526d5b !important; color:#ffffff !important;
  border:1px solid #526d5b !important;
}
.stButton>button *, .stDownloadButton>button * { color:#ffffff !important; }
[data-testid="stDataFrame"] { background:#ffffff !important; }
.note {
  background:#e8eee7 !important; color:#34483b !important;
  border-left-color:#526d5b !important;
}
</style>

""", unsafe_allow_html=True)

sample = Path("data/sample_feedback.csv")

with st.sidebar:
    st.markdown("## ✳️ SkinScope")
    st.caption("CUSTOMER INTELLIGENCE STUDIO")
    st.divider()
    st.markdown("### Research workspace")
    uploaded_files = st.file_uploader("Upload raw customer feedback", type=["csv", "xlsx", "xls", "pdf", "docx", "txt"], accept_multiple_files=True, help="Upload reviews, survey exports, interview documents or text files. SkinScope will extract and organise the feedback.")
    use_ai = st.toggle("AI-powered analysis", value=bool(os.getenv("OPENAI_API_KEY")))
    include_saved = st.toggle("Include saved feedback", value=False)
    persist_upload = st.toggle("Save uploaded feedback", value=False)
    st.divider()
    st.markdown("**Data & privacy**")
    st.caption("Only upload feedback you are authorised to process. When AI analysis is enabled, feedback text is sent to your configured OpenAI API.")
    st.caption("Maximum upload size is controlled by MAX_UPLOAD_MB.")

try:
    if uploaded_files:
        max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "20"))
        prepared_frames = []
        for uploaded_file in uploaded_files:
            if uploaded_file.size > max_upload_mb * 1024 * 1024:
                st.error(f"{uploaded_file.name} exceeds the configured {max_upload_mb} MB limit.")
                st.stop()
            frame, method = prepare_uploaded_file(uploaded_file.name, uploaded_file.getvalue(), use_openai=use_ai)
            if not frame.empty:
                prepared_frames.append(frame)
        extracted = pd.concat(prepared_frames, ignore_index=True) if prepared_frames else pd.DataFrame()
        if not extracted.empty:
            st.markdown("### Review extracted customer feedback")
            st.caption("Check the extracted text, source and product category. Correct or remove anything inaccurate before analysis. Nothing is saved automatically.")
            edited = st.data_editor(extracted, use_container_width=True, hide_index=True, num_rows="dynamic",
                                    column_config={"text": st.column_config.TextColumn("Customer feedback", width="large"),
                                                   "review_required": st.column_config.CheckboxColumn("Needs review")},
                                    disabled=["source_file", "extraction_status"], key="feedback_review_editor")
            edited = edited[edited["text"].fillna("").astype(str).str.strip().str.len() >= 3].copy()
            records = records_from_dataframe(edited)
            st.caption(f"{len(records)} feedback records ready for analysis across {len(uploaded_files)} uploaded file(s).")
        else:
            records = []
    elif sample.exists():
        records = load_csv(sample)
    else:
        records = []

    if include_saved:
        saved = load_feedback()
        known = {record.record_id for record in records}
        records.extend(record for record in saved if record.record_id not in known)

    if uploaded_files and persist_upload and st.sidebar.button("Save reviewed records to database"):
        real_records = [record for record in records if not record.is_synthetic]
        inserted = save_feedback(real_records)
        st.sidebar.success(f"Saved {inserted} new records.")
    insights = analyse_records(records, use_openai=use_ai)
    opportunities = discover_opportunities(records, insights)
except Exception as exc:
    st.error(f"Could not process feedback: {exc}")
    st.stop()

synthetic_count = sum(record.is_synthetic for record in records)
source_count = len({record.source for record in records})
st.markdown("""
<div class="hero">
  <div class="eyebrow">Beauty & consumer insights · Research workspace</div>
  <h1>Understand the skin behind the customer.</h1>
  <div class="hero-copy">Turn customer reviews, surveys and conversations into evidence-led skincare insights. Discover what frustrates customers, what they value, and where better products may be needed.</div>
  <span class="hero-tag">✳ AI-assisted research &nbsp;·&nbsp; Evidence-first insights</span>
</div>
""", unsafe_allow_html=True)

if uploaded_files:
    st.markdown('<div class="note">Your uploaded files have been extracted and organised. Review the editable records above; analysis uses the reviewed version.</div>', unsafe_allow_html=True)
elif synthetic_count:
    st.info("You are viewing clearly labelled synthetic demonstration feedback. Upload your own authorised data to begin customer research.")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Feedback analysed", f"{len(records):,}")
m2.metric("Negative / mixed", f"{sum(item.sentiment in {'negative', 'mixed'} for item in insights):,}")
m3.metric("Recurring needs", f"{len({need for item in insights for need in item.needs}):,}")
m4.metric("Opportunity ideas", f"{len(opportunities):,}")
st.caption(f"{source_count} feedback source types · {synthetic_count} synthetic demonstration records · {sum(item.analysis_method == 'openai' for item in insights)} AI-assisted analyses")

overview_tab, opportunities_tab, explore_tab, reports_tab = st.tabs(["Overview", "Product opportunities", "Explore feedback", "Research reports"])

with overview_tab:
    st.markdown('<div class="section-kicker">01 / Customer signals</div>', unsafe_allow_html=True)
    st.header("What customers are telling you")
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Sentiment snapshot")
        counts = sentiment_counts(insights)
        if counts:
            fig = px.pie(names=list(counts), values=list(counts.values()), hole=.68,
                         color=list(counts.keys()),
                         color_discrete_map={"positive":"#789783","negative":"#d69b91","neutral":"#c9cfc7","mixed":"#b7a0bd"})
            fig.update_traces(textposition="outside", textinfo="percent+label", marker_line_color="#ffffff", marker_line_width=3)
            fig.update_layout(showlegend=False, margin=dict(t=20,b=20,l=20,r=20), height=330,
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No feedback to analyse yet.")
    with right:
        st.subheader("Most mentioned complaints")
        complaints = pd.Series([theme for item in insights for theme in item.complaints]).value_counts().head(8)
        if not complaints.empty:
            fig = px.bar(x=complaints.values, y=complaints.index, orientation="h",
                         color=complaints.values, color_continuous_scale=["#dfe8df","#718879"])
            fig.update_layout(showlegend=False, coloraxis_showscale=False, height=330,
                              margin=dict(t=20,b=20,l=10,r=20), xaxis_title="Mentions", yaxis_title="",
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No complaint themes detected in this dataset.")

    st.markdown('<div class="section-kicker">02 / Needs & motivations</div>', unsafe_allow_html=True)
    st.header("What customers value")
    needs = sorted({value for item in insights for value in item.needs})
    motivations = sorted({value for item in insights for value in item.motivations})
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("**Customer needs**")
        if needs:
            for value in needs:
                st.markdown(f'<div class="insight-card" style="min-height:0;margin-bottom:9px"><div class="value">{value}</div></div>', unsafe_allow_html=True)
        else:
            st.caption("No recurring needs identified yet.")
    with b:
        st.markdown("**Buying motivations**")
        if motivations:
            for value in motivations:
                st.markdown(f'<div class="insight-card" style="min-height:0;margin-bottom:9px"><div class="value">{value}</div></div>', unsafe_allow_html=True)
        else:
            st.caption("Buying motivations have not been explicitly identified in this dataset.")

    st.markdown('<div class="section-kicker">03 / Trend watch</div>', unsafe_allow_html=True)
    st.header("How customer themes change over time")
    trend_rows = monthly_theme_counts(records, insights)
    momentum = theme_momentum(trend_rows)
    if trend_rows:
        trend_df = pd.DataFrame(trend_rows)
        fig = px.line(trend_df, x="month", y="mentions", color="theme", markers=True)
        fig.update_layout(height=370, margin=dict(t=20,b=20,l=10,r=10), xaxis_title="", yaxis_title="Feedback mentions",
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(pd.DataFrame(momentum), use_container_width=True, hide_index=True)
        st.caption("Direction compares the latest two months in which each theme appeared. It describes this dataset, not market growth.")
    else:
        st.info("Add feedback with collection dates across multiple months to explore theme movement.")

with opportunities_tab:
    st.markdown('<div class="section-kicker">04 / White-space discovery</div>', unsafe_allow_html=True)
    st.header("Product opportunity radar")
    st.caption("These are research hypotheses generated from recurring feedback—not commercially validated product concepts.")
    if opportunities:
        for index, opportunity in enumerate(opportunities, start=1):
            with st.expander(f"{index:02d}  ·  {opportunity.opportunity_name}  ·  Priority {opportunity.priority_score}/100", expanded=index == 1):
                st.markdown(f"**Customer problem**  \n{opportunity.customer_problem}")
                x, y, z = st.columns(3)
                x.metric("Evidence records", opportunity.evidence_count)
                y.metric("Source types", opportunity.source_count)
                z.metric("Confidence", opportunity.confidence.title())
                st.markdown("**Target customer segment**")
                st.write(opportunity.target_segment)
                st.markdown("**Desired product characteristics**")
                st.write(", ".join(opportunity.desired_characteristics))
                st.markdown("**Differentiation hypothesis**")
                st.write(opportunity.differentiation_hypothesis)
                st.markdown("**Evidence excerpts**")
                for quote in opportunity.supporting_evidence:
                    st.markdown(f"> {quote}")
                st.markdown("**Validation research to run next**")
                for task in opportunity.validation_research:
                    st.markdown(f"- {task}")
                st.caption(f"Source mix: {', '.join(opportunity.source_mix)} · Status: {opportunity.validation_status} · First seen: {opportunity.first_seen} · Last seen: {opportunity.last_seen}")
    else:
        st.info("At least two distinct feedback records sharing a theme are needed to suggest an opportunity.")

with explore_tab:
    st.markdown('<div class="section-kicker">05 / Research library</div>', unsafe_allow_html=True)
    st.header("Search and inspect original feedback")
    query = st.text_input("Semantic search", placeholder="e.g. sunscreen that feels light and leaves no white cast")
    if query:
        hits = similarity_search(query, [record.text for record in records])
        if hits:
            for index, score in hits:
                record = records[index]
                st.markdown(f'<div class="insight-card" style="margin-bottom:10px"><div class="label">{record.record_id} · {record.source} · Similarity {score:.2f}</div><div class="value" style="font-size:1rem;font-weight:500">{record.text}</div></div>', unsafe_allow_html=True)
        else:
            st.info("No matching terms found. Try a more descriptive search.")
    st.markdown("#### Feedback theme clusters")
    if len(records) >= 2:
        labels = cluster_texts([record.text for record in records])
        cluster_df = pd.DataFrame([
            {"cluster": f"Cluster {label + 1}", "record_id": record.record_id,
             "source": record.source, "text": record.text}
            for record, label in zip(records, labels)
        ])
        st.dataframe(cluster_df, use_container_width=True, hide_index=True)
    st.markdown("#### Original customer feedback")
    search = st.text_input("Filter feedback text", placeholder="Search for a phrase or complaint")
    filtered = [record for record in records if search.lower() in record.text.lower()] if search else records
    table = pd.DataFrame([
        {"record_id": record.record_id, "source": record.source, "category": record.product_category,
         "collected_at": record.collected_at.isoformat(), "synthetic": record.is_synthetic,
         "text": record.text}
        for record in filtered
    ])
    st.caption(f"Showing {len(filtered)} of {len(records)} feedback records")
    st.dataframe(table, use_container_width=True, hide_index=True)

with reports_tab:
    st.markdown('<div class="section-kicker">06 / Export & share</div>', unsafe_allow_html=True)
    st.header("Your research, ready to use")
    st.write("Export an evidence-linked summary for product discovery, customer research reviews or internal planning.")
    if records:
        report = build_markdown_report(records, insights, opportunities)
        st.download_button("Download research report (.md)", report, "skincare_research_report.md", use_container_width=True)
        st.download_button("Download feedback data (.csv)", table.to_csv(index=False) if "table" in locals() else pd.DataFrame([
            {"record_id": record.record_id, "source": record.source, "text": record.text}
            for record in records
        ]).to_csv(index=False), "skincare_feedback.csv", "text/csv", use_container_width=True)
    else:
        st.info("Upload feedback to generate a research report.")

st.divider()
st.caption("SkinScope · AI Skincare Customer Research Engine · Evidence-led insights, not medical advice or proof of product-market fit.")
