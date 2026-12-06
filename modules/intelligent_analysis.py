"""Intelligent Incident Analysis: NLP categorization, clustering, spike detection, and pattern mining."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import Pipeline

from config import ACTIVE_STATUSES


class IntelligentIncidentAnalyzer:
    """Applies justified NLP and statistical ML techniques over real SQLite incident records."""

    @staticmethod
    def _build_corpus(df: pd.DataFrame) -> pd.Series:
        titles = df["title"].fillna("").astype(str)
        descs = df["description"].fillna("").astype(str)
        return (titles + " " + descs).str.strip()

    def train_category_classifier(
        self,
        df: pd.DataFrame,
        algorithm: str = "Logistic Regression",
    ) -> Dict[str, Any]:
        """Train a TF-IDF text classifier to predict incident category from description.

        Reports honest cross-validation accuracy on the current dataset; refuses to fabricate
        metrics if the dataset is too small or lacks class diversity.
        """
        if df is None or len(df) < 16:
            return {
                "ready": False,
                "reason": "At least 16 incident records are required to train and cross-validate a text classifier.",
            }

        clean_df = df.dropna(subset=["category", "description"]).copy()
        class_counts = clean_df["category"].value_counts()
        valid_classes = class_counts[class_counts >= 2].index.tolist()
        clean_df = clean_df[clean_df["category"].isin(valid_classes)]

        if len(valid_classes) < 2 or len(clean_df) < 12:
            return {
                "ready": False,
                "reason": "At least 2 categories with >= 2 samples each are required for classification.",
            }

        X = self._build_corpus(clean_df)
        y = clean_df["category"].astype(str)

        if algorithm == "Random Forest":
            clf = RandomForestClassifier(n_estimators=120, random_state=42, class_weight="balanced")
        else:
            clf = LogisticRegression(max_iter=1000, random_state=42, class_weight="balanced")

        pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=2000)),
                ("clf", clf),
            ]
        )

        min_class_size = int(y.value_counts().min())
        cv_folds = min(5, min_class_size)
        cv_accuracy: Optional[float] = None
        if cv_folds >= 2:
            scores = cross_val_score(pipeline, X, y, cv=cv_folds, scoring="accuracy")
            cv_accuracy = round(float(scores.mean()) * 100.0, 2)

        pipeline.fit(X, y)
        return {
            "ready": True,
            "pipeline": pipeline,
            "algorithm": algorithm,
            "sample_count": len(clean_df),
            "num_classes": len(valid_classes),
            "cv_folds": cv_folds if cv_folds >= 2 else 0,
            "cv_accuracy_pct": cv_accuracy,
        }

    @staticmethod
    def predict_category(model_bundle: Dict[str, Any], text: str) -> Dict[str, Any]:
        """Predict top candidate categories with probabilities from a trained classifier."""
        if not model_bundle.get("ready"):
            return {"ok": False, "reason": model_bundle.get("reason", "Model not trained.")}
        if not text or len(text.strip()) < 5:
            return {"ok": False, "reason": "Enter at least 5 characters to classify."}

        pipeline: Pipeline = model_bundle["pipeline"]
        pred = pipeline.predict([text.strip()])[0]
        probs = pipeline.predict_proba([text.strip()])[0]
        classes = pipeline.classes_
        ranked = sorted(
            [{"category": str(c), "confidence_pct": round(float(p) * 100.0, 1)} for c, p in zip(classes, probs)],
            key=lambda x: x["confidence_pct"],
            reverse=True,
        )
        return {"ok": True, "predicted_category": str(pred), "top_candidates": ranked[:4]}

    def cluster_incidents(self, df: pd.DataFrame, n_clusters: int = 5) -> Dict[str, Any]:
        """Perform exploratory K-Means clustering over TF-IDF vectors of incident text."""
        if df is None or len(df) < 8:
            return {"ready": False, "reason": "Need at least 8 incidents for exploratory clustering."}

        k = max(2, min(int(n_clusters), len(df) // 2))
        corpus = self._build_corpus(df)
        vectorizer = TfidfVectorizer(stop_words="english", max_features=1200, ngram_range=(1, 2))
        tfidf_matrix = vectorizer.fit_transform(corpus)
        if tfidf_matrix.shape[1] < 2:
            return {"ready": False, "reason": "Insufficient text vocabulary to cluster incidents."}

        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(tfidf_matrix)

        work = df.copy()
        work["cluster_id"] = labels
        terms = np.array(vectorizer.get_feature_names_out())

        cluster_summaries = []
        for cid in range(k):
            sub = work[work["cluster_id"] == cid]
            center = km.cluster_centers_[cid]
            top_idx = center.argsort()[-5:][::-1]
            keywords = [str(terms[i]) for i in top_idx if center[i] > 0]
            top_cat = sub["category"].mode().iloc[0] if not sub["category"].mode().empty else "N/A"
            breach_rate = round(float(sub["is_breached"].mean()) * 100.0, 1) if "is_breached" in sub.columns else 0.0
            cluster_summaries.append(
                {
                    "cluster_id": f"Cluster {cid + 1}",
                    "incident_count": len(sub),
                    "dominant_category": top_cat,
                    "breach_rate_pct": breach_rate,
                    "top_keywords": ", ".join(keywords),
                    "sample_title": str(sub["title"].iloc[0]) if not sub.empty else "",
                }
            )

        summary_df = pd.DataFrame(cluster_summaries).sort_values("incident_count", ascending=False).reset_index(drop=True)
        return {"ready": True, "summary_df": summary_df, "clustered_df": work}

    @staticmethod
    def detect_volume_spikes(df: pd.DataFrame, z_threshold: float = 1.8) -> Dict[str, Any]:
        """Detect unusual daily spikes in incident volume using Z-score analysis."""
        if df is None or df.empty:
            return {"ready": False, "reason": "No incident records available."}

        work = df.copy()
        work["date"] = pd.to_datetime(work["created_at"], errors="coerce").dt.date
        work = work.dropna(subset=["date"])
        if work.empty:
            return {"ready": False, "reason": "No valid creation dates found."}

        daily = work.groupby("date").size().reset_index(name="incident_count").sort_values("date")
        if len(daily) < 5:
            return {"ready": False, "reason": "Need at least 5 distinct days of data for spike detection."}

        mean_cnt = float(daily["incident_count"].mean())
        std_cnt = float(daily["incident_count"].std(ddof=0))
        daily["rolling_7d_avg"] = daily["incident_count"].rolling(window=7, min_periods=1).mean().round(2)
        if std_cnt > 0:
            daily["z_score"] = ((daily["incident_count"] - mean_cnt) / std_cnt).round(2)
        else:
            daily["z_score"] = 0.0
        daily["is_spike"] = daily["z_score"] >= float(z_threshold)

        spikes = daily[daily["is_spike"]].sort_values("incident_count", ascending=False).copy()
        # Attach top category on each spike day
        if not spikes.empty:
            top_cats = []
            for d_val in spikes["date"]:
                sub = work[work["date"] == d_val]
                top_cats.append(sub["category"].mode().iloc[0] if not sub["category"].mode().empty else "Mixed")
            spikes["dominant_category"] = top_cats

        return {
            "ready": True,
            "daily_df": daily,
            "spikes_df": spikes.reset_index(drop=True),
            "daily_mean": round(mean_cnt, 2),
            "daily_std": round(std_cnt, 2),
        }

    def analyze_repeated_incidents(
        self,
        df: pd.DataFrame,
        similarity_threshold: float = 0.65,
    ) -> pd.DataFrame:
        """Identify recurring/repeated incident patterns via TF-IDF cosine similarity."""
        if df is None or len(df) < 4:
            return pd.DataFrame()

        corpus = self._build_corpus(df)
        vec = TfidfVectorizer(stop_words="english", max_features=1500)
        mat = vec.fit_transform(corpus)
        sim = cosine_similarity(mat)

        n = len(df)
        visited = set()
        groups: List[Dict[str, Any]] = []
        df_reset = df.reset_index(drop=True)

        for i in range(n):
            if i in visited:
                continue
            similar_idx = [j for j in range(n) if sim[i, j] >= similarity_threshold]
            if len(similar_idx) >= 2:
                for idx in similar_idx:
                    visited.add(idx)
                sub = df_reset.iloc[similar_idx]
                breached = int(sub["is_breached"].sum()) if "is_breached" in sub.columns else 0
                active = int(sub["status"].isin(ACTIVE_STATUSES).sum())
                groups.append(
                    {
                        "pattern_title": str(sub["title"].iloc[0]),
                        "category": str(sub["category"].mode().iloc[0]),
                        "occurrence_count": len(sub),
                        "active_tickets": active,
                        "breached_tickets": breached,
                        "sample_codes": ", ".join(sub["incident_code"].head(5).tolist()),
                    }
                )

        if not groups:
            return pd.DataFrame()
        return pd.DataFrame(groups).sort_values("occurrence_count", ascending=False).reset_index(drop=True)

    def generate_recommendations(self, df: pd.DataFrame) -> List[Dict[str, str]]:
        """Derive factual operational recommendations strictly from observed database patterns."""
        if df is None or df.empty:
            return []

        recs: List[Dict[str, str]] = []

        # 1. Highest-breach category
        if "is_breached" in df.columns:
            cat_stats = (
                df.groupby("category")
                .agg(total=("id", "count"), breached=("is_breached", "sum"))
                .reset_index()
            )
            cat_stats["breach_pct"] = (cat_stats["breached"] / cat_stats["total"]) * 100.0
            worst_cat = cat_stats.sort_values(["breached", "breach_pct"], ascending=False).iloc[0]
            if worst_cat["breached"] > 0:
                recs.append(
                    {
                        "area": "SLA Remediation Focus",
                        "severity": "High",
                        "finding": (
                            f"'{worst_cat['category']}' recorded {int(worst_cat['breached'])} SLA breaches "
                            f"out of {int(worst_cat['total'])} tickets ({worst_cat['breach_pct']:.1f}% breach rate)."
                        ),
                        "recommendation": (
                            f"Review L2/L3 escalation runbooks and automated triage rules for {worst_cat['category']} "
                            f"to reduce resolution turnaround time."
                        ),
                    }
                )

        # 2. Repeated incident patterns
        repeated = self.analyze_repeated_incidents(df)
        if not repeated.empty:
            top_rep = repeated.iloc[0]
            recs.append(
                {
                    "area": "Problem Management (Recurring Issue)",
                    "severity": "Medium",
                    "finding": (
                        f"Detected {int(top_rep['occurrence_count'])} similar incidents matching "
                        f"'{top_rep['pattern_title']}' in {top_rep['category']}."
                    ),
                    "recommendation": (
                        "Open a root-cause Problem Ticket and deploy a permanent fix or self-healing runbook "
                        "to eliminate recurring manual interventions."
                    ),
                }
            )

        # 3. Volume spike detection
        spike_res = self.detect_volume_spikes(df)
        if spike_res.get("ready") and not spike_res["spikes_df"].empty:
            top_spike = spike_res["spikes_df"].iloc[0]
            recs.append(
                {
                    "area": "Capacity & Incident Surge",
                    "severity": "High",
                    "finding": (
                        f"Volume spike on {top_spike['date']}: {int(top_spike['incident_count'])} tickets "
                        f"(Z-score {top_spike['z_score']:.2f} vs daily mean {spike_res['daily_mean']}), "
                        f"primarily in {top_spike['dominant_category']}."
                    ),
                    "recommendation": (
                        "Schedule post-incident capacity review and set proactive monitoring alerts "
                        "around the affected service components."
                    ),
                }
            )

        # 4. Active backlog concentration
        active_df = df[df["status"].isin(ACTIVE_STATUSES)]
        if not active_df.empty and "support_team" in active_df.columns:
            team_counts = active_df["support_team"].fillna("Unassigned").value_counts()
            top_team = team_counts.index[0]
            top_cnt = int(team_counts.iloc[0])
            recs.append(
                {
                    "area": "Workload Balancing",
                    "severity": "Medium",
                    "finding": f"'{top_team}' currently carries the largest active backlog with {top_cnt} open/in-progress tickets.",
                    "recommendation": "Consider cross-skilling or temporary ticket redistribution from high-backlog queues.",
                }
            )

        # 5. Reopened tickets check
        if "reopen_count" in df.columns:
            reopened = df[df["reopen_count"].fillna(0) > 0]
            if len(reopened) > 0:
                rate = (len(reopened) / len(df)) * 100.0
                recs.append(
                    {
                        "area": "Resolution Quality Assurance",
                        "severity": "Low" if rate < 10 else "Medium",
                        "finding": f"{len(reopened)} incidents ({rate:.1f}%) were reopened after resolution.",
                        "recommendation": "Enforce mandatory verification checklists and user confirmation before closing Critical/High tickets.",
                    }
                )

        return recs
