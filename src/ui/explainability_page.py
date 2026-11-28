"""
Explainable AI Insights Page for Streamlit Dashboard.
Visualizes global and local SHAP feature attributions, explaining model decisions transparently.
"""

from pathlib import Path
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image

from src.ui.components import render_header, apply_dark_theme_to_figure

BASE_DIR = Path(__file__).resolve().parent.parent.parent
FIGURES_DIR = BASE_DIR / "reports" / "figures"
REPORT_PATH = BASE_DIR / "reports" / "xai_report.txt"

# Feature definitions for interactive exploration
FEATURE_EXPLANATIONS = {
    "transaction_type_COLLECT_REQUEST": {
        "name": "Inbound Collect Request Channel",
        "category": "Payment Channel",
        "description": "Indicates pull-based payment requests where the recipient solicits funds from the user. Scammers routinely abuse this rail to trick victims into entering their UPI PIN under the false pretense of receiving money.",
        "impact": "Largest positive driver of fraud probability (+2.60 to +3.80 log-odds boost)."
    },
    "suspicious_message": {
        "name": "Scam Keyword / Urgency Lure Present",
        "category": "Social Engineering",
        "description": "Binary flag indicating whether the transaction remark or SMS contains high-risk trigger phrases like 'electricity disconnection', 'KYC expired', 'lottery winner', or 'AnyDesk'.",
        "impact": "Second highest fraud driver (+1.80 to +2.70 log-odds boost)."
    },
    "suspicious_activity_score": {
        "name": "Compound Anomaly Score (0-8)",
        "category": "Behavioral Anomaly",
        "description": "Aggregated heuristic counter tallying active behavioral irregularities (e.g. off-peak hours, new device, velocity spike, new recipient).",
        "impact": "Strong non-linear correlation with fraud risk (+0.80 per additional anomaly flag)."
    },
    "receiver_age_days": {
        "name": "Recipient Account Age (Days)",
        "category": "Counterparty Telemetry",
        "description": "Measures the maturity of the recipient VPA. Cybercrime syndicates rely on disposable, recently created 'mule' accounts (< 14 days old) to receive illicit transfers before abandoning them.",
        "impact": "Inversely related to risk: young accounts dramatically increase fraud probability."
    },
    "high_amount_flag": {
        "name": "High Amount Anomaly (Threshold > ₹3,335.20)",
        "category": "Transaction Value",
        "description": "Identifies transfers exceeding the 90th percentile of routine user expenditures.",
        "impact": "Moderately increases risk, especially when paired with unfamiliar beneficiaries."
    },
    "night_transaction": {
        "name": "Off-Peak Night Window (00:00 - 05:00)",
        "category": "Temporal Anomaly",
        "description": "Captures transfers initiated in late night / early morning hours when cognitive alertness is lowered.",
        "impact": "Increases fraud probability, especially in urgency-based extortion scams."
    },
    "failed_attempts": {
        "name": "Prior Failed Authentication Count",
        "category": "Authentication Distress",
        "description": "Tracks repeated failed PIN attempts prior to current transaction, signalling possible session hijacking or brute-force distress.",
        "impact": "Significantly amplifies suspicion."
    },
    "device_location_risk": {
        "name": "Combined Device & Geo Mismatch",
        "category": "Device Security",
        "description": "Flags concurrent alterations in device fingerprint and geographical access node.",
        "impact": "Critical indicator of account takeover (ATO)."
    }
}


def render_explainability_page() -> None:
    """Render the Explainable AI Insights page."""
    render_header(
        title="Explainable AI Insights (SHAP)",
        subtitle="Unpacking black-box neural & tree decisions into transparent, game-theoretic feature contributions",
        icon="🧠"
    )

    st.markdown(
        """
        ### 🔍 Why Explainable AI (XAI) Is Essential for UPI Security
        In financial fraud prevention, an opaque binary prediction (*"Transaction Blocked"*) is inadequate.
        Users need to understand **why** an action is flagged so they can recognize social engineering manipulation in real time.
        Our system integrates **SHAP (Shapley Additive Explanations)**—a game-theoretic framework that computes the exact marginal
        contribution of every transaction attribute toward the final risk assessment.
        """
    )

    tabs = st.tabs([
        "📊 Global Feature Importance",
        "🔬 Local Transaction Waterfall",
        "📖 Feature Dictionary & Impacts",
        "📜 Formal XAI Audit Report"
    ])

    # Tab 1: Global Importance
    with tabs[0]:
        st.markdown("#### 🌐 Population-Level Risk Attribution")
        st.write(
            "Global explanations summarize the decision boundaries learned by the champion model across thousands of UPI transactions. "
            "Features with the highest Mean |SHAP| values are the most influential determinants of fraud."
        )

        col1, col2 = st.columns(2)
        with col1:
            bar_path = FIGURES_DIR / "shap_bar_plot.png"
            if bar_path.exists():
                st.image(str(bar_path), caption="Global Mean |SHAP| Feature Ranking", use_container_width=True)
            else:
                st.info("SHAP bar plot figure will appear here.")

        with col2:
            summary_path = FIGURES_DIR / "shap_summary_plot.png"
            if summary_path.exists():
                st.image(str(summary_path), caption="SHAP Summary Beeswarm Plot (Directionality & Magnitude)", use_container_width=True)
            else:
                st.info("SHAP summary plot figure will appear here.")

        st.markdown(
            """
            > **Key Global Finding:** Inbound **`COLLECT_REQUEST`** rails and **`suspicious_message`** lures represent 
            > over **60% of all feature importance** in fraudulent UPI transactions. Attackers heavily exploit payment 
            > pull requests paired with social engineering urgency.
            """
        )

    # Tab 2: Local Waterfall
    with tabs[1]:
        st.markdown("#### 🎯 Individual Transaction Risk Decomposition")
        st.write(
            "Local SHAP explanations explain a **single specific transaction**. Starting from the population base expected value "
            "(baseline log-odds of ~ -5.76), each feature pushes the risk prediction higher (red) or lower (green)."
        )

        waterfall_path = FIGURES_DIR / "shap_waterfall_plot.png"
        if waterfall_path.exists():
            st.image(str(waterfall_path), caption="Local SHAP Waterfall Attribution (Simulated High-Risk Collect Scam)", use_container_width=True)
        else:
            st.info("Local waterfall plot figure will appear here.")

        st.markdown(
            """
            - 🔴 **Red Arrows (Positive SHAP):** Push the log-odds toward **FRAUD** (e.g. `COLLECT_REQUEST=1`, `suspicious_message=1`, `receiver_age_days=7`).
            - 🟢 **Green Arrows (Negative SHAP):** Pull the log-odds toward **LEGITIMATE** (e.g. `failed_attempts=0`, regular business hours).
            """
        )

    # Tab 3: Feature Dictionary
    with tabs[2]:
        st.markdown("#### 📚 Interactive Feature Attribution Dictionary")
        st.write("Inspect how the model interprets each behavioral attribute:")

        selected_feat = st.selectbox(
            "Select an attribute to inspect:",
            options=list(FEATURE_EXPLANATIONS.keys()),
            format_func=lambda k: f"{FEATURE_EXPLANATIONS[k]['name']} ({k})"
        )

        feat_info = FEATURE_EXPLANATIONS[selected_feat]
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.5rem; margin-top: 1rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem;">
                    <h3 style="margin: 0; color: #f9fafb;">{feat_info['name']}</h3>
                    <span class="cyber-tag" style="color: #06b6d4; border-color: #0891b2;">{feat_info['category']}</span>
                </div>
                <div style="color: #9ca3af; font-size: 0.85rem; font-family: monospace; margin-bottom: 1rem;">
                    Internal Column: <strong>{selected_feat}</strong>
                </div>
                <div style="color: #e5e7eb; font-size: 0.95rem; line-height: 1.6; margin-bottom: 1rem;">
                    <strong>Domain Purpose:</strong><br>{feat_info['description']}
                </div>
                <div style="background-color: #0b0f19; border-left: 3px solid #3b82f6; padding: 0.75rem 1rem; border-radius: 0 8px 8px 0; color: #93c5fd; font-size: 0.9rem;">
                    <strong>SHAP Impact:</strong> {feat_info['impact']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # Tab 4: Formal Report
    with tabs[3]:
        st.markdown("#### 📜 Formal XAI Audit Report")
        if REPORT_PATH.exists():
            with open(REPORT_PATH, "r", encoding="utf-8") as f:
                report_text = f.read()
            st.text_area("Audit Report Transcript", value=report_text, height=400, disabled=True)
        else:
            st.info("XAI audit report not found at `reports/xai_report.txt`.")

