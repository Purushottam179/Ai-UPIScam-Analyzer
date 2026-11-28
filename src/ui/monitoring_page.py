"""
Live Fraud Monitoring Dashboard Page.

Simulates real-time UPI payment surveillance for fintech fraud operations teams.
Features automated fictional stream ingestion, live ML inference, dynamic threat alerting,
triage management, and interactive analytics.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.services.fraud_detector import UPIFraudDetector
from src.services.transaction_simulator import TransactionStreamSimulator
from src.services.monitoring_engine import FraudMonitoringEngine
from src.ui.components import (
    render_header,
    render_metric_card,
    apply_dark_theme_to_figure
)


def _init_monitoring_session_state(detector: UPIFraudDetector) -> None:
    """Initialize session state storage for the live monitoring console."""
    if "monitoring_history" not in st.session_state:
        st.session_state["monitoring_history"] = []

    if "monitoring_alerts" not in st.session_state:
        st.session_state["monitoring_alerts"] = []

    if "monitoring_status" not in st.session_state:
        st.session_state["monitoring_status"] = "PAUSED"

    if "monitoring_interval" not in st.session_state:
        st.session_state["monitoring_interval"] = 2

    if "monitoring_fraud_mode" not in st.session_state:
        st.session_state["monitoring_fraud_mode"] = "auto"

    if "monitoring_simulator" not in st.session_state:
        st.session_state["monitoring_simulator"] = TransactionStreamSimulator(seed=None, fraud_ratio=0.18)

    if "monitoring_engine" not in st.session_state:
        st.session_state["monitoring_engine"] = FraudMonitoringEngine(fraud_detector=detector)


def render_kpi_metrics_bar(summary: Dict[str, Any]) -> None:
    """Render top operational KPI metric cards."""
    col1, col2, col3, col4, col5, col6 = st.columns(6)

    status_icon = "🟢" if summary["status"] == "RUNNING" else "⏸️"
    status_color = "#10b981" if summary["status"] == "RUNNING" else "#f59e0b"

    with col1:
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 0.75rem; text-align: center;">
                <div style="font-size: 0.7rem; color: #9ca3af; text-transform: uppercase; font-weight: 700;">Status</div>
                <div style="font-size: 1.25rem; font-weight: 800; color: {status_color}; margin-top: 0.25rem;">
                    {status_icon} {summary["status"]}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    with col2:
        render_metric_card(
            title="Total Monitored",
            value=f"{summary['total_monitored']:,}",
            subtitle="Simulated stream records"
        )

    with col3:
        render_metric_card(
            title="High Risk (τ ≥ 0.30)",
            value=str(summary["high_risk_count"]),
            delta="Urgent Review",
            delta_color="negative" if summary["high_risk_count"] > 0 else "neutral",
            subtitle="Flagged by ML & rules"
        )

    with col4:
        render_metric_card(
            title="Suspicious",
            value=str(summary["medium_risk_count"]),
            subtitle="Medium risk warnings"
        )

    with col5:
        render_metric_card(
            title="Safe Payments",
            value=str(summary["low_risk_count"]),
            delta="Normal",
            delta_color="positive",
            subtitle="Routine baseline"
        )

    with col6:
        alert_delta = f"{summary['unreviewed_alerts']} Pending" if summary['unreviewed_alerts'] > 0 else "All Clear"
        render_metric_card(
            title="Security Alerts",
            value=f"{summary['total_alerts']}",
            delta=alert_delta,
            delta_color="negative" if summary['unreviewed_alerts'] > 0 else "positive",
            subtitle="Active triage items"
        )


def _render_feed_tab(
    engine: FraudMonitoringEngine,
    history: List[Dict[str, Any]]
) -> None:
    """Render Live Transaction Feed with filters and forensic inspector."""
    st.markdown("### 🔴 Real-Time Simulated Transaction Stream")

    if not history:
        st.info("ℹ️ No transactions currently in the monitoring stream. Click **▶️ Start Stream** or **⚡ Ingest 1 Transaction** in the control bar to simulate incoming UPI payments.")
        return

    # Filter controls
    f_col1, f_col2 = st.columns([1, 2])
    with f_col1:
        risk_filter = st.selectbox(
            "Filter by Risk Tier",
            options=["ALL", "HIGH RISK", "SUSPICIOUS", "SAFE"],
            index=0,
            key="stream_risk_filter"
        )
    with f_col2:
        search_query = st.text_input(
            "Search Telemetry (ID, Receiver, VPA)",
            placeholder="e.g. SIM-TXN-1005, Electricity, aarav@oksbi",
            key="stream_search_query"
        )

    filtered_txns = engine.filter_transactions(
        history=history,
        risk_filter=risk_filter,
        search_query=search_query
    )

    st.markdown(
        f"<div style='font-size: 0.8rem; color: #9ca3af; margin-bottom: 0.5rem;'>Displaying <strong>{len(filtered_txns)}</strong> of {len(history)} monitored transactions:</div>",
        unsafe_allow_html=True
    )

    # Tabular preview
    table_rows = []
    for t in filtered_txns:
        table_rows.append({
            "Transaction ID": t["transaction_id"],
            "Timestamp": t["timestamp"],
            "Amount (₹)": f"₹{t['transaction_amount']:,.2f}",
            "Receiver": t["receiver_name"],
            "UPI ID": t["receiver_upi_id"],
            "Rail": t["transaction_type"],
            "Fraud Prob": f"{t['fraud_probability']:.1%}",
            "Risk Tier": t["risk_category"],
            "Patterns": t["pattern_count"],
            "Alert": "🚨 Yes" if t["has_alert"] else "—"
        })

    df_table = pd.DataFrame(table_rows)
    st.dataframe(
        df_table,
        use_container_width=True,
        hide_index=True,
        height=320
    )

    # Forensic Inspection Expander
    st.markdown("---")
    st.markdown("#### 🔍 Deep Transaction Forensic Inspector")
    if filtered_txns:
        txn_ids = [t["transaction_id"] for t in filtered_txns]
        selected_txn_id = st.selectbox("Select Transaction to Inspect", options=txn_ids, key="inspect_txn_select")
        selected_txn = next((t for t in filtered_txns if t["transaction_id"] == selected_txn_id), None)

        if selected_txn:
            col_a, col_b = st.columns([1, 1])
            with col_a:
                st.markdown(
                    f"""
                    <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem;">
                        <div style="font-size: 0.85rem; font-weight: 700; color: #06b6d4; margin-bottom: 0.5rem;">
                            📋 Transaction Metadata & Risk Assessment
                        </div>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>ID:</strong> <code>{selected_txn['transaction_id']}</code></p>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Timestamp:</strong> {selected_txn['timestamp']}</p>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Amount:</strong> ₹{selected_txn['transaction_amount']:,.2f}</p>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Receiver:</strong> {selected_txn['receiver_name']} (<code>{selected_txn['receiver_upi_id']}</code>)</p>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Rail:</strong> {selected_txn['transaction_type']}</p>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Model Fraud Probability:</strong> <span style="color: {selected_txn['color_badge']}; font-weight: 700;">{selected_txn['fraud_probability']:.2%}</span> (Threshold τ = 0.30)</p>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Risk Category:</strong> <span style="background-color: {selected_txn['color_badge']}22; color: {selected_txn['color_badge']}; padding: 0.2rem 0.5rem; border-radius: 4px; font-weight: 700;">{selected_txn['risk_category']}</span></p>
                        <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Recommended Action:</strong> {selected_txn['recommended_action']}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            with col_b:
                st.markdown(
                    """
                    <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem;">
                        <div style="font-size: 0.85rem; font-weight: 700; color: #f59e0b; margin-bottom: 0.5rem;">
                            ⚠️ Active Risk Indicators & Behavioral Patterns
                        </div>
                    """,
                    unsafe_allow_html=True
                )
                if selected_txn["detected_patterns"]:
                    for pat in selected_txn["detected_patterns"]:
                        st.markdown(f"- 🔴 **Pattern:** `{pat}`")
                else:
                    st.markdown("<p style='font-size: 0.8rem; color: #10b981;'>✅ No abnormal behavioral anomaly patterns detected.</p>", unsafe_allow_html=True)

                if selected_txn["factors_increasing_risk"]:
                    st.markdown("<div style='font-size: 0.8rem; font-weight: 700; color: #ef4444; margin-top: 0.5rem;'>Top Factors Increasing Fraud Score:</div>", unsafe_allow_html=True)
                    for f in selected_txn["factors_increasing_risk"][:4]:
                        if isinstance(f, dict):
                            st.markdown(f"<span style='font-size: 0.75rem; color: #fca5a5;'>• {f.get('feature_name', str(f))}: +{f.get('shap_value', 0):.3f} impact</span>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"<span style='font-size: 0.75rem; color: #fca5a5;'>• {str(f)}</span>", unsafe_allow_html=True)

                st.markdown("</div>", unsafe_allow_html=True)


def _render_alerts_tab(
    engine: FraudMonitoringEngine,
    alerts: List[Dict[str, Any]]
) -> None:
    """Render Alert Management Console with filtering and review workflow."""
    st.markdown("### 🚨 Security Alert Triage & Incident Management")
    st.caption("Review, triage, and annotate simulated threats generated by ML risk thresholds and multi-factor rules.")

    if not alerts:
        st.success("✅ No security alerts detected in the current monitoring stream.")
        return

    c1, c2 = st.columns([1, 1])
    with c1:
        sev_filter = st.selectbox(
            "Filter Severity",
            options=["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"],
            index=0,
            key="alert_sev_filter"
        )
    with c2:
        rev_filter = st.selectbox(
            "Filter Review Status",
            options=["ALL", "UNREVIEWED", "REVIEWED"],
            index=0,
            key="alert_rev_filter"
        )

    filtered_alerts = engine.filter_alerts(
        alerts=alerts,
        severity_filter=sev_filter,
        review_filter=rev_filter
    )

    st.markdown(
        f"<div style='font-size: 0.8rem; color: #9ca3af; margin-bottom: 0.75rem;'>Showing <strong>{len(filtered_alerts)}</strong> of {len(alerts)} alerts:</div>",
        unsafe_allow_html=True
    )

    if not filtered_alerts:
        st.info("ℹ️ No alerts match the selected severity and review status filters.")
        return

    severity_colors = {
        "CRITICAL": "#ef4444",
        "HIGH": "#f97316",
        "MEDIUM": "#f59e0b",
        "LOW": "#06b6d4"
    }

    for alert in filtered_alerts:
        sev = alert["severity"]
        color = severity_colors.get(sev, "#9ca3af")
        is_reviewed = alert["reviewed"]
        rev_badge = "✅ REVIEWED" if is_reviewed else "🔔 PENDING REVIEW"
        rev_color = "#10b981" if is_reviewed else "#ef4444"

        with st.container():
            st.markdown(
                f"""
                <div style="background-color: #111827; border-left: 4px solid {color}; border-top: 1px solid #1f2937; border-right: 1px solid #1f2937; border-bottom: 1px solid #1f2937; border-radius: 6px; padding: 0.9rem; margin-bottom: 0.75rem;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
                        <div>
                            <span style="background-color: {color}22; color: {color}; border: 1px solid {color}55; padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.75rem; font-weight: 800;">
                                {sev} SEVERITY
                            </span>
                            <span style="font-size: 0.9rem; font-weight: 700; color: #f9fafb; margin-left: 0.5rem;">
                                {alert['alert_id']}
                            </span>
                            <span style="color: #6b7280; font-size: 0.8rem; margin-left: 0.5rem;">
                                Linked Txn: <code>{alert['transaction_id']}</code>
                            </span>
                        </div>
                        <div>
                            <span style="color: {rev_color}; font-size: 0.75rem; font-weight: 700; background-color: {rev_color}22; padding: 0.2rem 0.5rem; border-radius: 4px;">
                                {rev_badge}
                            </span>
                            <span style="color: #9ca3af; font-size: 0.75rem; margin-left: 0.5rem;">
                                {alert['timestamp']}
                            </span>
                        </div>
                    </div>
                    <div style="font-size: 0.85rem; color: #e5e7eb; margin: 0.4rem 0;">
                        <strong>Trigger Reason:</strong> {alert['reason']}
                    </div>
                    <div style="font-size: 0.8rem; color: #9ca3af; margin: 0.2rem 0;">
                        <strong>Target:</strong> {alert['receiver_name']} (<code>{alert['receiver_upi_id']}</code>) | <strong>Amount:</strong> ₹{alert['transaction_amount']:,.2f}
                    </div>
                    <div style="font-size: 0.8rem; color: #06b6d4; margin-top: 0.3rem;">
                        <strong>Recommended Protocol:</strong> {alert['recommended_action']}
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Interactive Review Toggle & Notes
            col_act1, col_act2 = st.columns([1, 4])
            with col_act1:
                button_label = "Mark as Pending" if is_reviewed else "Mark as Reviewed"
                if st.button(button_label, key=f"btn_rev_{alert['alert_id']}"):
                    engine.mark_alert_reviewed(alerts, alert["alert_id"], reviewed=not is_reviewed)
                    st.rerun()

            with col_act2:
                if alert["reviewed_at"]:
                    st.caption(f"Reviewed at {alert['reviewed_at']}")


def _render_analytics_tab(history: List[Dict[str, Any]], alerts: List[Dict[str, Any]]) -> None:
    """Render 6 interactive Plotly surveillance charts."""
    st.markdown("### 📊 Live Surveillance Analytics & Threat Trends")
    st.caption("Empirical visual telemetry aggregated across the active simulation session.")

    if not history:
        st.info("ℹ️ No simulated telemetry recorded yet. Start monitoring to generate empirical charts.")
        return

    df_hist = pd.DataFrame(history)

    # Row 1: Volume over Time & Risk Category Donut
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("##### 1. Monitored Volume & Cumulative Risk Over Time")
        # Reverse to chronological order for line plotting
        df_chrono = df_hist.iloc[::-1].copy().reset_index(drop=True)
        df_chrono["cumulative_monitored"] = range(1, len(df_chrono) + 1)
        df_chrono["is_high_risk"] = df_chrono["risk_category"].astype(str).str.contains("HIGH", case=False).astype(int)
        df_chrono["cumulative_high_risk"] = df_chrono["is_high_risk"].cumsum()

        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(
            x=list(range(1, len(df_chrono) + 1)),
            y=df_chrono["cumulative_monitored"],
            name="Total Monitored",
            line=dict(color="#06b6d4", width=2)
        ))
        fig1.add_trace(go.Scatter(
            x=list(range(1, len(df_chrono) + 1)),
            y=df_chrono["cumulative_high_risk"],
            name="Cumulative High Risk",
            line=dict(color="#ef4444", width=2)
        ))
        fig1.update_layout(
            xaxis_title="Transaction Sequence Index",
            yaxis_title="Count",
            height=280,
            margin=dict(l=20, r=20, t=30, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(apply_dark_theme_to_figure(fig1), use_container_width=True)

    with c2:
        st.markdown("##### 2. Risk Category Distribution")
        risk_counts = df_hist["risk_category"].value_counts().reset_index()
        risk_counts.columns = ["category", "count"]

        color_map = {
            "SAFE": "#10b981",
            "LOW RISK": "#10b981",
            "SUSPICIOUS": "#f59e0b",
            "MEDIUM RISK": "#f59e0b",
            "HIGH RISK": "#ef4444"
        }
        fig2 = px.pie(
            risk_counts,
            names="category",
            values="count",
            hole=0.45,
            color="category",
            color_discrete_map=color_map
        )
        fig2.update_layout(
            height=280,
            margin=dict(l=20, r=20, t=30, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(apply_dark_theme_to_figure(fig2), use_container_width=True)

    # Row 2: Fraud Probability Distribution & Amount Trends
    c3, c4 = st.columns(2)

    with c3:
        st.markdown("##### 3. Model Fraud Probability Distribution")
        fig3 = go.Figure()
        fig3.add_trace(go.Histogram(
            x=df_hist["fraud_probability"],
            nbinsx=15,
            marker_color="#3b82f6",
            opacity=0.85,
            name="Probabilities"
        ))
        # Add vertical line for cutoff threshold tau=0.30
        fig3.add_vline(
            x=0.30,
            line_width=2,
            line_dash="dash",
            line_color="#ef4444",
            annotation_text="Cutoff τ=0.30",
            annotation_position="top right"
        )
        fig3.update_layout(
            xaxis_title="Model Fraud Probability",
            yaxis_title="Transactions",
            height=280,
            margin=dict(l=20, r=20, t=30, b=20)
        )
        st.plotly_chart(apply_dark_theme_to_figure(fig3), use_container_width=True)

    with c4:
        st.markdown("##### 4. Transaction Amount Trends by Risk Category")
        fig4 = px.strip(
            df_hist,
            x="risk_category",
            y="transaction_amount",
            color="risk_category",
            color_discrete_map=color_map,
            hover_data=["transaction_id", "receiver_name"]
        )
        fig4.update_layout(
            xaxis_title="Risk Tier",
            yaxis_title="Amount (₹)",
            height=280,
            margin=dict(l=20, r=20, t=30, b=20),
            showlegend=False
        )
        st.plotly_chart(apply_dark_theme_to_figure(fig4), use_container_width=True)

    # Row 3: Alert Frequency & Pattern Breakdown
    c5, c6 = st.columns(2)

    with c5:
        st.markdown("##### 5. Alert Frequency by Severity Tier")
        if alerts:
            df_alts = pd.DataFrame(alerts)
            sev_counts = df_alts["severity"].value_counts().reset_index()
            sev_counts.columns = ["severity", "count"]
            sev_color_map = {
                "CRITICAL": "#ef4444",
                "HIGH": "#f97316",
                "MEDIUM": "#f59e0b",
                "LOW": "#06b6d4"
            }
            fig5 = px.bar(
                sev_counts,
                x="severity",
                y="count",
                color="severity",
                color_discrete_map=sev_color_map
            )
            fig5.update_layout(
                xaxis_title="Severity",
                yaxis_title="Alert Count",
                height=280,
                margin=dict(l=20, r=20, t=30, b=20),
                showlegend=False
            )
            st.plotly_chart(apply_dark_theme_to_figure(fig5), use_container_width=True)
        else:
            st.info("No security alerts generated yet.")

    with c6:
        st.markdown("##### 6. Suspicious Behavioral Patterns Frequency")
        all_patterns = []
        for t in history:
            all_patterns.extend(t.get("detected_patterns", []))

        if all_patterns:
            pat_series = pd.Series(all_patterns).value_counts().reset_index()
            pat_series.columns = ["pattern", "count"]
            fig6 = px.bar(
                pat_series.head(8),
                y="pattern",
                x="count",
                orientation="h",
                color="count",
                color_continuous_scale="Reds"
            )
            fig6.update_layout(
                yaxis_title="",
                xaxis_title="Detections",
                height=280,
                margin=dict(l=20, r=20, t=30, b=20),
                coloraxis_showscale=False
            )
            st.plotly_chart(apply_dark_theme_to_figure(fig6), use_container_width=True)
        else:
            st.info("No suspicious behavioral patterns triggered yet.")


def render_monitoring_page(detector: UPIFraudDetector) -> None:
    """
    Main entry point for rendering the Live Fraud Monitoring Dashboard.

    Args:
        detector: Fitted UPIFraudDetector instance.
    """
    # 1. Page Header & Security Notice
    render_header(
        title="Live Fraud Monitoring Console",
        subtitle="Simulated real-time UPI payment surveillance, behavioral anomaly detection, and security operations triage."
    )

    st.markdown(
        """
        <div style="background-color: #1e1b4b; border: 1px solid #4338ca; border-radius: 8px; padding: 0.75rem 1rem; margin-bottom: 1.25rem;">
            <div style="display: flex; align-items: center;">
                <span style="font-size: 1.2rem; margin-right: 0.6rem;">📡</span>
                <span style="font-size: 0.85rem; color: #c7d2fe; font-weight: 500;">
                    <strong>SIMULATION ENVIRONMENT:</strong> This console generates fictional UPI transactions to demonstrate automated fraud surveillance, risk threshold decisions, and alert triage. It does <em>not</em> connect to real banking switches or process genuine payments.
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 2. State Initialization
    _init_monitoring_session_state(detector)
    sim: TransactionStreamSimulator = st.session_state["monitoring_simulator"]
    engine: FraudMonitoringEngine = st.session_state["monitoring_engine"]
    history: List[Dict[str, Any]] = st.session_state["monitoring_history"]
    alerts: List[Dict[str, Any]] = st.session_state["monitoring_alerts"]
    status: str = st.session_state["monitoring_status"]

    # 3. Stream Control Toolbar
    st.markdown("#### 🎛️ Surveillance Stream Controls")
    ctrl_col1, ctrl_col2, ctrl_col3, ctrl_col4 = st.columns([2, 1.2, 1.2, 1.2])

    with ctrl_col1:
        if status == "RUNNING":
            if st.button("⏸️ Pause Monitoring", use_container_width=True, type="primary"):
                st.session_state["monitoring_status"] = "PAUSED"
                st.rerun()
        else:
            if st.button("▶️ Start Monitoring", use_container_width=True, type="primary"):
                st.session_state["monitoring_status"] = "RUNNING"
                st.rerun()

    with ctrl_col2:
        if st.button("⚡ Ingest 1 Txn", use_container_width=True):
            fraud_mode = st.session_state.get("monitoring_fraud_mode", "auto")
            raw_txn = sim.generate_transaction(fraud_mode=fraud_mode)
            engine.process_and_ingest(raw_txn, history, alerts)
            st.rerun()

    with ctrl_col3:
        if st.button("🚀 Ingest Batch (+5)", use_container_width=True):
            fraud_mode = st.session_state.get("monitoring_fraud_mode", "auto")
            for _ in range(5):
                raw_txn = sim.generate_transaction(fraud_mode=fraud_mode)
                engine.process_and_ingest(raw_txn, history, alerts)
            st.rerun()

    with ctrl_col4:
        if st.button("🔄 Reset Session", use_container_width=True):
            st.session_state["monitoring_history"] = []
            st.session_state["monitoring_alerts"] = []
            st.session_state["monitoring_status"] = "PAUSED"
            sim.reset()
            st.rerun()

    # Simulator parameters expander
    with st.expander("⚙️ Configure Stream Parameters & Threat Profiles", expanded=False):
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            st.session_state["monitoring_fraud_mode"] = st.selectbox(
                "Threat Injection Mode",
                options=["auto", "fraud", "legitimate"],
                index=["auto", "fraud", "legitimate"].index(st.session_state.get("monitoring_fraud_mode", "auto")),
                format_func=lambda x: {
                    "auto": "Realistic Mixture (~18% Threat Ratio)",
                    "fraud": "High Threat Surge (100% Anomalous/Fraudulent)",
                    "legitimate": "Clean Baseline (100% Routine Legitimate)"
                }[x]
            )
        with p_col2:
            st.session_state["monitoring_interval"] = st.select_slider(
                "Stream Advance Interval",
                options=[1, 2, 3, 5],
                value=st.session_state.get("monitoring_interval", 2),
                format_func=lambda x: f"{x} second{'s' if x > 1 else ''}"
            )

    # 4. Live Runner Fragment
    # If RUNNING, dynamically schedule periodic stream generation
    if status == "RUNNING":
        run_interval = float(st.session_state.get("monitoring_interval", 2))

        @st.fragment(run_every=run_interval)
        def _live_stream_tick():
            fraud_mode = st.session_state.get("monitoring_fraud_mode", "auto")
            raw_txn = sim.generate_transaction(fraud_mode=fraud_mode)
            engine.process_and_ingest(raw_txn, history, alerts)
            st.markdown(
                f"<div style='font-size: 0.75rem; color: #10b981; margin: 0.2rem 0;'>⚡ Stream active: Ingested <code>{raw_txn['transaction_id']}</code> ({raw_txn['transaction_type']}) at {raw_txn['timestamp']}</div>",
                unsafe_allow_html=True
            )

        _live_stream_tick()

    st.markdown("---")

    # 5. Render Top Operational KPI Summary
    summary = engine.get_monitoring_summary(
        history=history,
        alerts=alerts,
        status=st.session_state["monitoring_status"]
    )
    render_kpi_metrics_bar(summary)

    st.markdown("---")

    # 6. Tabbed Workspace
    tab1, tab2, tab3 = st.tabs([
        "🔴 Live Transaction Feed",
        f"🚨 Security Alerts ({len(alerts)})",
        "📊 Surveillance Analytics"
    ])

    with tab1:
        _render_feed_tab(engine, history)

    with tab2:
        _render_alerts_tab(engine, alerts)

    with tab3:
        _render_analytics_tab(history, alerts)
