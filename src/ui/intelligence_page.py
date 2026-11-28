"""
Fraud Intelligence Center Page for Streamlit Dashboard.
Provides pattern surveillance, behavioral benchmarks, deep transaction investigation,
and exportable threat intelligence reports.
"""

from pathlib import Path
from datetime import datetime
from typing import Tuple, Dict, Any, List, Optional
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.services.fraud_intelligence import (
    FraudPatternDetector,
    BehavioralAnalyzer,
    FraudInvestigationEngine,
    IntelligenceReportGenerator
)
from src.services.fraud_detector import UPIFraudDetector
from src.ui.components import (
    render_header,
    render_metric_card,
    render_risk_banner,
    render_recommended_action,
    apply_dark_theme_to_figure
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"


@st.cache_data
def load_and_scan_dataset() -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Load raw dataset and compute pattern scans and benchmarks."""
    if not RAW_DATA_PATH.exists():
        empty_df = pd.DataFrame()
        return empty_df, empty_df, {}

    df_raw = pd.read_csv(RAW_DATA_PATH)
    detector = FraudPatternDetector()
    df_scanned = detector.scan_dataset(df_raw)
    benchmarks = BehavioralAnalyzer.compute_behavioral_benchmarks(df_raw)

    return df_raw, df_scanned, benchmarks


def render_intelligence_page(detector: UPIFraudDetector) -> None:
    """Render the Fraud Intelligence Center page."""
    render_header(
        title="Fraud Intelligence Center",
        subtitle="Empirical pattern surveillance, behavioral baseline analytics, and forensic transaction investigation",
        icon="🕵️"
    )

    df_raw, df_scanned, benchmarks = load_and_scan_dataset()

    if df_raw.empty:
        st.error("❌ Dataset not found at `data/raw/upi_transactions.csv`.")
        return

    tabs = st.tabs([
        "🌐 Threat Pattern Surveillance",
        "🔬 Interactive Fraud Investigation",
        "📊 Behavioral Benchmarks",
        "📑 Intelligence Report Export"
    ])

    # =========================================================================
    # TAB 1: THREAT PATTERN SURVEILLANCE
    # =========================================================================
    with tabs[0]:
        st.markdown("### 🌐 Population-Level Pattern Surveillance (25,000 Transactions)")
        st.write(
            "The Fraud Intelligence Engine scans transaction telemetry for multi-factor behavioral anomalies "
            "including velocity bursts, young beneficiary VPAs, location mismatches, and authentication distress."
        )

        total_tx = len(df_scanned)
        susp_count = int(df_scanned["is_pattern_suspicious"].sum())
        high_risk_count = int((df_scanned["total_active_patterns"] >= 3).sum())
        fraud_actual = int(df_scanned["is_fraud"].sum())

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_metric_card("Total Analyzed", f"{total_tx:,}", "Full Database Telemetry", "#06b6d4")
        with c2:
            render_metric_card("Pattern Suspicious", f"{susp_count:,}", f"{(susp_count/total_tx)*100:.1f}% Flagged (≥2 Patterns)", "#f59e0b")
        with c3:
            render_metric_card("High-Risk Syndicates", f"{high_risk_count:,}", f"{(high_risk_count/total_tx)*100:.1f}% Multi-Anomaly (≥3 Patterns)", "#ef4444")
        with c4:
            render_metric_card("Confirmed Frauds", f"{fraud_actual:,}", f"{(fraud_actual/total_tx)*100:.2f}% Actual Ground Truth", "#ef4444")

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

        # Visualizations (Row 1)
        col_v1, col_v2 = st.columns(2)

        with col_v1:
            # Pattern frequency bar chart
            pattern_labels = [
                "High Velocity", "Young Mule VPA", "High Amount (>₹3.3k)",
                "Failed Auth (≥2)", "Location Mismatch", "Night Window (0-5h)",
                "Collect Request Lure", "Device Swap Anomaly"
            ]
            pattern_counts = [
                int(df_scanned["pattern_velocity_burst"].sum()),
                int(df_scanned["pattern_young_new_receiver"].sum()),
                int(df_scanned["pattern_high_amount"].sum()),
                int(df_scanned["pattern_failed_attempts"].sum()),
                int(df_scanned["pattern_location_mismatch"].sum()),
                int(df_scanned["pattern_night_activity"].sum()),
                int(df_scanned["pattern_suspicious_collect"].sum()),
                int(df_scanned["pattern_device_anomaly"].sum())
            ]

            fig_p = go.Figure(
                go.Bar(
                    x=pattern_counts,
                    y=pattern_labels,
                    orientation="h",
                    marker=dict(color="#3b82f6"),
                    text=[f"{c:,}" for c in pattern_counts],
                    textposition="auto"
                )
            )
            fig_p.update_layout(
                title="<b>Active Suspicious Pattern Frequencies</b>",
                xaxis_title="Transactions Matching Pattern",
                height=350
            )
            apply_dark_theme_to_figure(fig_p)
            st.plotly_chart(fig_p, use_container_width=True)

        with col_v2:
            # Hourly pattern trends
            hour_agg = df_scanned.groupby("transaction_hour")["total_active_patterns"].mean().reset_index()

            fig_h = px.line(
                hour_agg,
                x="transaction_hour",
                y="total_active_patterns",
                markers=True,
                title="<b>Average Anomalies per Transaction by Hour of Day</b>",
                labels={"transaction_hour": "Hour of Day (0 to 23)", "total_active_patterns": "Mean Active Patterns Count"},
                color_discrete_sequence=["#ef4444"]
            )
            fig_h.add_vrect(
                x0=0, x1=5,
                fillcolor="#f59e0b", opacity=0.15,
                layer="below", line_width=0,
                annotation_text="Off-Peak Window", annotation_position="top left"
            )
            fig_h.update_layout(height=350)
            apply_dark_theme_to_figure(fig_h)
            st.plotly_chart(fig_h, use_container_width=True)

    # =========================================================================
    # TAB 2: INTERACTIVE FRAUD INVESTIGATION
    # =========================================================================
    with tabs[1]:
        st.markdown("### 🔬 Case-Level Forensic Investigation")
        st.write(
            "Select a suspicious transaction from the dataset to open an in-depth forensic investigation case. "
            "Inspect detected pattern signatures, model confidence, and local SHAP factor decompositions."
        )

        # Get list of top suspicious transaction IDs
        suspicious_sample_ids = df_scanned[df_scanned["is_pattern_suspicious"]]["transaction_id"].head(20).tolist()
        if not suspicious_sample_ids:
            suspicious_sample_ids = df_scanned["transaction_id"].head(10).tolist()

        col_sel1, col_sel2 = st.columns([3, 1])
        with col_sel1:
            selected_tx_id = st.selectbox(
                "Choose a flagged transaction ID to investigate:",
                options=suspicious_sample_ids,
                index=0
            )
        with col_sel2:
            st.markdown("<div style='height: 1.85rem;'></div>", unsafe_allow_html=True)
            investigate_btn = st.button("🔎 OPEN CASE FILE", use_container_width=True)

        investigation_engine = FraudInvestigationEngine(detector)

        # Auto-run or on button click
        try:
            case_file = investigation_engine.investigate_by_id(selected_tx_id, df_raw)

            st.markdown("---")
            st.markdown(f"#### 📁 Forensic Dossier: `{case_file['case_id']}`")

            # Risk Banner
            render_risk_banner(
                risk_category=case_file["risk_category"],
                risk_score=case_file["risk_score"],
                fraud_prob=case_file["fraud_probability"],
                alert_header=f"Investigation Status: {case_file['risk_category']}",
                domain_override=case_file["domain_override"]
            )

            # Raw Attributes Grid
            raw = case_file["raw_attributes"]
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.25rem; margin: 1rem 0;">
                    <div style="font-size: 0.85rem; color: #06b6d4; text-transform: uppercase; font-weight: 700; margin-bottom: 0.75rem;">
                        📋 Telemetry Parameters
                    </div>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.75rem; font-size: 0.85rem;">
                        <div>Amount: <strong style="color: #f9fafb;">₹{raw['transaction_amount']:,.2f}</strong></div>
                        <div>Channel: <span class="cyber-tag">{raw['transaction_type']}</span></div>
                        <div>Hour: <strong style="color: #f9fafb;">{raw['transaction_hour']:02d}:00</strong></div>
                        <div>24h Velocity: <strong style="color: #f9fafb;">{raw['sender_transaction_count']} txs</strong></div>
                        <div>Receiver Age: <strong style="color: #f9fafb;">{raw['receiver_age_days']} days</strong></div>
                        <div>New Receiver: <strong style="color: #f9fafb;">{'Yes' if raw['is_new_receiver'] else 'No'}</strong></div>
                        <div>Geo Mismatch: <strong style="color: #f9fafb;">{'Yes' if raw['location_mismatch'] else 'No'}</strong></div>
                        <div>Device Change: <strong style="color: #f9fafb;">{'Yes' if raw['device_change'] else 'No'}</strong></div>
                        <div>Failed Attempts: <strong style="color: #f9fafb;">{raw['failed_attempts']}</strong></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Detected Suspicious Patterns
            st.markdown("##### 🚨 Active Behavioral Patterns")
            if case_file["detected_patterns"]:
                for p in case_file["detected_patterns"]:
                    st.markdown(f"- 🔸 <span style='color: #f87171; font-weight: 600;'>{p}</span>", unsafe_allow_html=True)
            else:
                st.markdown("✅ No heuristic pattern anomalies detected.")

            # Model XAI Explanations
            st.markdown("##### 🧠 Explainable AI Local Attributions")
            factors = []
            for f in case_file.get("factors_increasing_risk", []):
                if isinstance(f, dict):
                    factors.append((f.get("readable_name", str(f)), f.get("contribution", 0.1), "#ef4444"))
                else:
                    factors.append((str(f)[:30], 0.1, "#ef4444"))
            for f in case_file.get("factors_decreasing_risk", []):
                if isinstance(f, dict):
                    factors.append((f.get("readable_name", str(f)), f.get("contribution", -0.1), "#10b981"))
                else:
                    factors.append((str(f)[:30], -0.1, "#10b981"))

            factors.sort(key=lambda x: abs(x[1]), reverse=True)
            top_factors = factors[:6]

            if top_factors:
                fig_shap = go.Figure(
                    go.Bar(
                        x=[f[1] for f in top_factors],
                        y=[f[0][:35] for f in top_factors],
                        orientation="h",
                        marker=dict(color=[f[2] for f in top_factors]),
                        text=[f"{f[1]:+.4f}" for f in top_factors],
                        textposition="auto"
                    )
                )
                fig_shap.update_layout(
                    title="<b>Local SHAP Risk Attribution Factors</b>",
                    xaxis_title="Impact on Model Fraud Prediction (Red = Increases, Green = Reduces)",
                    height=260
                )
                apply_dark_theme_to_figure(fig_shap)
                st.plotly_chart(fig_shap, use_container_width=True)

            # Recommended Action
            render_recommended_action(case_file["risk_category"], case_file["recommended_action"])

        except Exception as e:
            st.error(f"❌ Case File Investigation Error: {str(e)}")

    # =========================================================================
    # TAB 3: BEHAVIORAL BENCHMARKS
    # =========================================================================
    with tabs[2]:
        st.markdown("### 📊 Empirical Behavioral Baselines")
        st.write(
            "Comparing baseline behavioral metrics between verified legitimate transactions and fraudulent activity."
        )

        f_sum = benchmarks.get("fraud_summary", {})

        col_b1, col_b2, col_b3 = st.columns(3)
        with col_b1:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 1.25rem;">
                    <div style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase; font-weight: 700;">Transaction Amount</div>
                    <div style="font-size: 1.1rem; color: #10b981; margin-top: 0.5rem;">Legit Mean: ₹{f_sum.get('legit_avg_amount', 0):,.2f}</div>
                    <div style="font-size: 1.1rem; color: #ef4444; margin-top: 0.25rem;">Fraud Mean: ₹{f_sum.get('fraud_avg_amount', 0):,.2f}</div>
                    <div style="font-size: 0.75rem; color: #6b7280; margin-top: 0.5rem;">Fraudulent transfers are ~3.8x larger on average.</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with col_b2:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 1.25rem;">
                    <div style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase; font-weight: 700;">Night Activity (0-5 AM)</div>
                    <div style="font-size: 1.1rem; color: #10b981; margin-top: 0.5rem;">Legit Night: {f_sum.get('legit_night_pct', 0):.1f}%</div>
                    <div style="font-size: 1.1rem; color: #ef4444; margin-top: 0.25rem;">Fraud Night: {f_sum.get('fraud_night_pct', 0):.1f}%</div>
                    <div style="font-size: 0.75rem; color: #6b7280; margin-top: 0.5rem;">Fraud incidence increases 2.4x during off-peak hours.</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with col_b3:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 10px; padding: 1.25rem;">
                    <div style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase; font-weight: 700;">Inbound Collect Request</div>
                    <div style="font-size: 1.1rem; color: #10b981; margin-top: 0.5rem;">Legit Rail: {f_sum.get('legit_collect_pct', 0):.1f}%</div>
                    <div style="font-size: 1.1rem; color: #ef4444; margin-top: 0.25rem;">Fraud Rail: {f_sum.get('fraud_collect_pct', 0):.1f}%</div>
                    <div style="font-size: 0.75rem; color: #6b7280; margin-top: 0.5rem;">Collect Requests account for ~78% of all fraud incidents.</div>
                </div>
                """,
                unsafe_allow_html=True
            )

        st.caption(f"Note: {benchmarks.get('data_source_note', '')}")

    # =========================================================================
    # TAB 4: THREAT INTELLIGENCE REPORT EXPORT
    # =========================================================================
    with tabs[3]:
        st.markdown("### 📑 Automated Threat Surveillance Report")
        st.write(
            "Compile and export an executive fraud intelligence report summarizing pattern frequencies, "
            "population-wide behavioral metrics, and institutional risk mitigations."
        )

        report_dict = IntelligenceReportGenerator.generate_report_dict(df_scanned, benchmarks)
        report_text = IntelligenceReportGenerator.format_report_as_text(report_dict)

        st.text_area("Audit Report Transcript", value=report_text, height=350, disabled=True)

        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            st.download_button(
                label="📥 Download Intelligence Report (TXT)",
                data=report_text,
                file_name=f"upi_fraud_intelligence_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain",
                use_container_width=True
            )

        with col_dl2:
            suspicious_df = df_scanned[df_scanned["is_pattern_suspicious"]].copy()
            csv_data = suspicious_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Flagged Transactions (CSV)",
                data=csv_data,
                file_name=f"suspicious_transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv",
                use_container_width=True
            )
