"""
Model Performance Page for Streamlit Dashboard.
Displays empirical model benchmarking, confusion matrix, ROC/PR curves, and threshold calibration.
"""

from pathlib import Path
import json
import streamlit as st
import pandas as pd
from PIL import Image

from src.ui.components import render_header, render_metric_card

BASE_DIR = Path(__file__).resolve().parent.parent.parent
METADATA_PATH = BASE_DIR / "artifacts" / "models" / "model_metadata.json"
FIGURES_DIR = BASE_DIR / "reports" / "figures"
REPORT_PATH = BASE_DIR / "reports" / "model_evaluation_report.txt"


@st.cache_data
def load_performance_metadata() -> dict:
    """Load verified model metadata from training and evaluation."""
    if not METADATA_PATH.exists():
        return {}
    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def render_performance_page() -> None:
    """Render the Model Performance benchmarking page."""
    render_header(
        title="Model Performance & Validation Audit",
        subtitle="Empirical evaluation on holdout test partition (5,000 transactions) with threshold calibration",
        icon="🎯"
    )

    metadata = load_performance_metadata()
    if not metadata:
        st.error("❌ Model metadata not found at `artifacts/models/model_metadata.json`.")
        return

    champ_name = metadata.get("selected_champion_model", "Gradient Boosting")
    opt_metrics = metadata.get("optimal_evaluation_metrics", {})
    cm = opt_metrics.get("confusion_matrix", {"tn": 4554, "fp": 103, "fn": 54, "tp": 289})

    # Champion Model Banner
    st.markdown(
        f"""
        <div style="background: linear-gradient(135deg, rgba(6, 182, 212, 0.1) 0%, rgba(59, 130, 246, 0.1) 100%); border: 1px solid #0891b2; border-radius: 12px; padding: 1.25rem 1.5rem; margin-bottom: 1.5rem;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="font-size: 0.75rem; text-transform: uppercase; color: #06b6d4; font-weight: 700; letter-spacing: 0.08em;">Selected Champion Architecture</span>
                    <h2 style="margin: 0.2rem 0 0 0; color: #f9fafb; font-size: 1.6rem;">🏆 {champ_name}</h2>
                </div>
                <div style="text-align: right;">
                    <span class="cyber-tag" style="border-color: #06b6d4; color: #67e8f9; font-size: 0.85rem;">
                        Optimized Cutoff: τ = {opt_metrics.get('threshold', 0.30):.2f}
                    </span>
                </div>
            </div>
            <p style="margin: 0.75rem 0 0 0; color: #cbd5e1; font-size: 0.9rem; line-height: 1.5;">
                Selected based on 5-fold cross-validated <strong>PR-AUC (0.8969)</strong>. Decision threshold was 
                specifically tuned from default 0.50 to <strong>0.30</strong> on training folds, expanding fraud recall from 
                <strong>76.68% to 84.26%</strong> while preserving an ultra-low False Positive Rate of <strong>2.21%</strong>.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Core Metrics Cards (Row 1)
    st.markdown("### 📊 Holdout Test Partition Metrics (N = 5,000)")
    c1, c2, c3, c4, c5, c6 = st.columns(6)

    with c1:
        render_metric_card("Accuracy", f"{opt_metrics.get('accuracy', 0.9686)*100:.2f}%", "Overall", "#10b981")
    with c2:
        render_metric_card("Recall (Caught)", f"{opt_metrics.get('recall', 0.8426)*100:.2f}%", "+7.58% via τ=0.30", "#10b981")
    with c3:
        render_metric_card("Precision", f"{opt_metrics.get('precision', 0.7372)*100:.2f}%", "73.7% Alert Reliability", "#3b82f6")
    with c4:
        render_metric_card("F1-Score", f"{opt_metrics.get('f1_score', 0.7864):.4f}", "Harmonic Mean", "#3b82f6")
    with c5:
        render_metric_card("PR-AUC", f"{opt_metrics.get('pr_auc', 0.8985):.4f}", "Precision-Recall", "#06b6d4")
    with c6:
        render_metric_card("ROC-AUC", f"{opt_metrics.get('roc_auc', 0.9896):.4f}", "Discriminative Power", "#06b6d4")

    st.markdown("---")

    # Confusion Matrix Breakdown
    st.markdown("### 🔲 Holdout Confusion Matrix Breakdown")
    col_cm1, col_cm2, col_cm3, col_cm4 = st.columns(4)

    with col_cm1:
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #10b981; border-radius: 10px; padding: 1rem; text-align: center;">
                <div style="font-size: 0.75rem; color: #10b981; text-transform: uppercase; font-weight: 700;">True Negatives (TN)</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #f9fafb; margin: 0.25rem 0;">{cm.get('tn', 4554):,}</div>
                <div style="font-size: 0.75rem; color: #9ca3af;">Legitimate transactions correctly verified (Specificity: {opt_metrics.get('specificity', 0.9779)*100:.2f}%)</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_cm2:
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #10b981; border-radius: 10px; padding: 1rem; text-align: center;">
                <div style="font-size: 0.75rem; color: #10b981; text-transform: uppercase; font-weight: 700;">True Positives (TP)</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #f9fafb; margin: 0.25rem 0;">{cm.get('tp', 289):,}</div>
                <div style="font-size: 0.75rem; color: #9ca3af;">Fraudulent scams successfully intercepted (Recall: {opt_metrics.get('recall', 0.8426)*100:.2f}%)</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_cm3:
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #f59e0b; border-radius: 10px; padding: 1rem; text-align: center;">
                <div style="font-size: 0.75rem; color: #f59e0b; text-transform: uppercase; font-weight: 700;">False Positives (FP)</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #f9fafb; margin: 0.25rem 0;">{cm.get('fp', 103):,}</div>
                <div style="font-size: 0.75rem; color: #9ca3af;">Legit payments paused for cognitive nudge (FPR: {opt_metrics.get('fpr', 0.0221)*100:.2f}%)</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_cm4:
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #ef4444; border-radius: 10px; padding: 1rem; text-align: center;">
                <div style="font-size: 0.75rem; color: #ef4444; text-transform: uppercase; font-weight: 700;">False Negatives (FN)</div>
                <div style="font-size: 1.6rem; font-weight: 800; color: #f9fafb; margin: 0.25rem 0;">{cm.get('fn', 54):,}</div>
                <div style="font-size: 0.75rem; color: #9ca3af;">Scams missed without secondary heuristic (FNR: {opt_metrics.get('fnr', 0.1574)*100:.2f}%)</div>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")

    # Evaluation Curves Visual Gallery
    st.markdown("### 📈 Visual Evaluation Charts")
    tab_cm, tab_roc, tab_pr, tab_thresh, tab_comp = st.tabs([
        "🔲 Confusion Matrix Heatmap",
        "📉 ROC Curve",
        "🎯 Precision-Recall Curve",
        "⚖️ Threshold Optimization",
        "⚔️ Model Comparison"
    ])

    with tab_cm:
        p = FIGURES_DIR / "confusion_matrix.png"
        if p.exists():
            st.image(str(p), use_container_width=True)
        else:
            st.info("Confusion matrix figure not found.")

    with tab_roc:
        p = FIGURES_DIR / "roc_curve.png"
        if p.exists():
            st.image(str(p), use_container_width=True)
        else:
            st.info("ROC curve figure not found.")

    with tab_pr:
        p = FIGURES_DIR / "precision_recall_curve.png"
        if p.exists():
            st.image(str(p), use_container_width=True)
        else:
            st.info("Precision-Recall curve figure not found.")

    with tab_thresh:
        p = FIGURES_DIR / "threshold_analysis.png"
        if p.exists():
            st.image(str(p), use_container_width=True)
        else:
            st.info("Threshold analysis figure not found.")

    with tab_comp:
        p = FIGURES_DIR / "model_comparison.png"
        if p.exists():
            st.image(str(p), use_container_width=True)
        else:
            st.info("Model comparison figure not found.")

    # Candidate Comparison Table
    st.markdown("### ⚔️ Candidate Estimator Benchmark (Test Holdout Partition)")
    summary_models = metadata.get("model_performance_summary", {})
    if summary_models:
        rows = []
        for name, data in summary_models.items():
            rows.append({
                "Model Architecture": name,
                "CV PR-AUC": data.get("cv_pr_auc"),
                "Test Accuracy": f"{data.get('test_accuracy', 0)*100:.2f}%",
                "Test Recall": f"{data.get('test_recall', 0)*100:.2f}%",
                "Test Precision": f"{data.get('test_precision', 0)*100:.2f}%",
                "Test F1-Score": data.get("test_f1"),
                "Test ROC-AUC": data.get("test_roc_auc"),
                "Test PR-AUC": data.get("test_pr_auc"),
                "Train Time (s)": data.get("training_time_sec")
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

