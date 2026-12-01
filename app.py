import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

from skincare_engine.analysis import analyse_records, sentiment_counts
from skincare_engine.ingestion import load_csv, records_from_dataframe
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
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
:root { --ink:#26352f; --muted:#738078; --sage:#718879; --sage-dark:#50695a; --sage-pale:#eaf0e9; --rose:#d9a9a2; --cream:#f7f6f1; --card:#ffffff; --line:#e8e9e2; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:var(--cream); color:var(--ink); }
[data-testid="stHeader"] { background:rgba(247,246,241,.88); }
.block-container { padding-top:2rem; padding-bottom:3rem; max-width:1440px; }
h1,h2,h3 { color:var(--ink); }
h1 { font-family:'Playfair Display',serif !important; font-size:2.65rem !important; letter-spacing:-.7px; }
h2 { font-size:1.45rem !important; font-weight:700 !important; }
h3 { font-size:1.08rem !important; font-weight:700 !important; }
p, label, .stCaption { color:var(--muted); }
[data-testid="stSidebar"] { background:#f0f1eb; border-right:1px solid var(--line); }
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 { font-family:'Playfair Display',serif; }
div[data-testid="stMetric"] { background:var(--card); border:1px solid var(--line); padding:18px 20px; border-radius:16px; box-shadow:0 4px 18px rgba(38,53,47,.035); }
div[data-testid="stMetric"] label { color:var(--muted); font-size:.83rem; }
div[data-testid="stMetric"] [data-testid="stMetricValue"] { color:var(--ink); font-size:2rem; font-weight:700; }
.stButton>button, .stDownloadButton>button { border-radius:10px; border:1px solid #cbd5ca; background:var(--sage-dark); color:white; font-weight:600; padding:.55rem 1rem; }
.stButton>button:hover, .stDownloadButton>button:hover { background:#405849; color:white; border-color:#405849; }
.stTextInput input, .stSelectbox div[data-baseweb="select"] { border-radius:10px; }
[data-testid="stExpander"] { background:white; border:1px solid var(--line); border-radius:14px; }
[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
hr { border-color:var(--line); }
.hero { background:linear-gradient(115deg,#e9eee6 0%,#f8eee9 100%); border:1px solid #e4e8df; border-radius:22px; padding:30px 34px; margin-bottom:24px; }
.eyebrow { text-transform:uppercase; letter-spacing:2px; color:var(--sage-dark); font-size:.72rem; font-weight:700; margin-bottom:9px; }
.hero-copy { color:#637168; font-size:1rem; max-width:740px; line-height:1.65; }
.hero-tag { display:inline-block; margin-top:14px; padding:7px 12px; border-radius:30px; background:rgba(255,255,255,.7); color:var(--sage-dark); font-size:.78rem; font-weight:600; }
.section-kicker { color:var(--sage-dark); font-size:.72rem; letter-spacing:1.7px; text-transform:uppercase; font-weight:700; margin:10px 0 4px; }
.insight-card { background:white; border:1px solid var(--line); border-radius:15px; padding:16px 18px; min-height:112px; }
.insight-card .label { color:var(--muted); font-size:.78rem; margin-bottom:8px; }
.insight-card .value { color:var(--ink); font-size:1.2rem; font-weight:700; }
.note { background:#edf2ed; border-left:4px solid var(--sage); padding:12px 15px; border-radius:8px; color:#526458; font-size:.88rem; }
.small-muted { color:var(--muted); font-size:.8rem; }
</style>
""", unsafe_allow_html=True)

sample = Path("data/sample_feedback.csv")

with st.sidebar:
    st.markdown("## ✳️ SkinScope")
    st.caption("CUSTOMER INTELLIGENCE STUDIO")
    st.divider()
    st.markdown("### Research workspace")
    uploaded = st.file_uploader("Import customer feedback", type=["csv"], help="Upload an authorised CSV export. Required column: text.")
    use_ai = st.toggle("AI-powered analysis", value=bool(os.getenv("OPENAI_API_KEY")))
    include_saved = st.toggle("Include saved feedback", value=False)
    persist_upload = st.toggle("Save uploaded feedback", value=False)
    st.divider()
    st.markdown("**Data & privacy**")
    st.caption("Only upload feedback you are authorised to process. When AI analysis is enabled, feedback text is sent to your configured OpenAI API.")
    st.caption("Maximum upload size is controlled by MAX_UPLOAD_MB.")

try:
    if uploaded:
        max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "20"))
        if uploaded.size > max_upload_mb * 1024 * 1024:
            st.error(f"Upload exceeds the configured {max_upload_mb} MB limit.")
            st.stop()
        records = records_from_dataframe(pd.read_csv(uploaded))
    elif sample.exists():
        records = load_csv(sample)
    else:
        records = []

    if include_saved:
        saved = load_feedback()
        known = {record.record_id for record in records}
        records.extend(record for record in saved if record.record_id not in known)

    if uploaded and persist_upload and st.sidebar.button("Save records to database"):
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

if uploaded:
    st.markdown('<div class="note">Your uploaded dataset is being analysed. Review the source records and evidence before acting on any insight.</div>', unsafe_allow_html=True)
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
