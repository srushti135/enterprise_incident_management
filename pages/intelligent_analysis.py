"""Page 8: Intelligent Incident Analysis (NLP, Clustering, Spike Detection, Recommendations)."""

from __future__ import annotations

from typing import Dict

import streamlit as st

from components.charts import chart_spike_timeline
from components.sidebar import render_page_header
from components.tables import render_empty_state
from modules.incident_management import IncidentManagementService
from modules.intelligent_analysis import IntelligentIncidentAnalyzer


def render_intelligent_analysis_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Intelligent Incident Analysis",
        "Applied NLP & statistical ML over actual SQLite incident descriptions: TF-IDF auto-categorization, K-Means clustering, Z-score spike detection, and recurring pattern mining.",
    )

    inc_svc: IncidentManagementService = services["incidents"]
    analyzer: IntelligentIncidentAnalyzer = services["ai"]

    df = inc_svc.list_incidents()
    if df.empty:
        render_empty_state("No Incidents to Analyze", "Add or load incident records to run ML and statistical analysis.")
        return

    tab_clf, tab_spikes, tab_repeat, tab_cluster, tab_recs = st.tabs(
        [
            "NLP Auto-Categorizer",
            "Volume Spike Detection",
            "Repeated Incident Mining",
            "K-Means Topic Clustering",
            "Data-Driven Recommendations",
        ]
    )

    with tab_clf:
        st.markdown("Trains a **TF-IDF + Supervised Classifier** directly on your current database incident titles & descriptions.")
        algo = st.selectbox("Classification Algorithm", ["Logistic Regression", "Random Forest"], index=0)
        bundle = analyzer.train_category_classifier(df, algorithm=algo)

        if not bundle.get("ready"):
            st.warning(bundle.get("reason"))
        else:
            m1, m2, m3 = st.columns(3)
            m1.metric("Training Samples", bundle["sample_count"])
            m2.metric("Distinct Categories", bundle["num_classes"])
            cv_val = f"{bundle['cv_accuracy_pct']:.1f}% ({bundle['cv_folds']}-fold CV)" if bundle["cv_accuracy_pct"] is not None else "N/A"
            m3.metric("Cross-Validated Accuracy", cv_val)

            sample_input = st.text_area(
                "Test Incident Description",
                value="Production PostgreSQL database connection pool exhausted causing checkout API timeouts.",
                height=95,
            )
            if st.button("Classify Description", type="primary"):
                res = analyzer.predict_category(bundle, sample_input)
                if res.get("ok"):
                    st.success(f"Predicted Category: **{res['predicted_category']}**")
                    st.dataframe(res["top_candidates"], width="stretch", hide_index=True)
                else:
                    st.warning(res.get("reason"))

    with tab_spikes:
        z_thresh = st.slider("Spike Z-Score Threshold", min_value=1.0, max_value=3.5, value=1.8, step=0.1)
        spike_res = analyzer.detect_volume_spikes(df, z_threshold=z_thresh)
        if not spike_res.get("ready"):
            st.info(spike_res.get("reason"))
        else:
            s1, s2, s3 = st.columns(3)
            s1.metric("Daily Mean Volume", spike_res["daily_mean"])
            s2.metric("Daily Std Dev", spike_res["daily_std"])
            s3.metric("Spike Days Detected", len(spike_res["spikes_df"]))

            st.plotly_chart(chart_spike_timeline(spike_res["daily_df"]), width="stretch")
            if not spike_res["spikes_df"].empty:
                st.subheader("Flagged Unusual Volume Spikes")
                st.dataframe(spike_res["spikes_df"], width="stretch", hide_index=True)
            else:
                st.info("No days exceeded the configured Z-score spike threshold.")

    with tab_repeat:
        sim_thresh = st.slider("TF-IDF Cosine Similarity Threshold", min_value=0.40, max_value=0.90, value=0.65, step=0.05)
        rep_df = analyzer.analyze_repeated_incidents(df, similarity_threshold=sim_thresh)
        if rep_df.empty:
            st.info("No repeated incident clusters found at the current similarity threshold.")
        else:
            st.caption(f"Detected **{len(rep_df)}** recurring incident pattern(s)")
            st.dataframe(rep_df, width="stretch", hide_index=True)

    with tab_cluster:
        n_clusters = st.slider("Number of Exploratory K-Means Clusters", min_value=2, max_value=8, value=5)
        clust_res = analyzer.cluster_incidents(df, n_clusters=n_clusters)
        if not clust_res.get("ready"):
            st.info(clust_res.get("reason"))
        else:
            st.dataframe(clust_res["summary_df"], width="stretch", hide_index=True)

    with tab_recs:
        recs = analyzer.generate_recommendations(df)
        if not recs:
            st.info("No actionable anomaly recommendations triggered for the current dataset.")
        else:
            for rec in recs:
                sev_color = "#EF4444" if rec["severity"] == "High" else ("#F59E0B" if rec["severity"] == "Medium" else "#0284C7")
                st.markdown(
                    f"""
                    <div class="surface-card" style="border-left: 4px solid {sev_color};">
                        <div style="font-size:0.78rem; font-weight:700; text-transform:uppercase; color:{sev_color};">
                            {rec['area']} â€¢ {rec['severity']} Priority Finding
                        </div>
                        <div style="margin-top:0.35rem; font-size:0.93rem; color:#0F172A;">
                            <strong>Observed Pattern:</strong> {rec['finding']}
                        </div>
                        <div style="margin-top:0.3rem; font-size:0.9rem; color:#334155;">
                            <strong>Recommended Action:</strong> {rec['recommendation']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
