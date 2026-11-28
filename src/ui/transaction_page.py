"""
Transaction Risk Analyzer Page for Streamlit Dashboard.
Evaluates pending UPI transactions using the fitted machine learning pipeline and XAI attributions.
"""

from datetime import datetime
from typing import Dict, Any, Optional
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from src.services.fraud_detector import UPIFraudDetector
from src.ui.components import (
    render_header,
    render_risk_banner,
    render_recommended_action,
    render_golden_rule_banner,
    apply_dark_theme_to_figure
)

PRESETS = {
    "Select a Scenario Preset...": None,
    "☕ Routine Merchant QR (₹150 - Safe)": {
        "transaction_amount": 150.0,
        "transaction_type": "P2M",
        "transaction_hour": 14,
        "sender_transaction_count": 5,
        "receiver_age_days": 240,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    },
    "🌙 Late-Night Transfer to New VPA (₹4,200 - Medium Risk)": {
        "transaction_amount": 4200.0,
        "transaction_type": "P2P",
        "transaction_hour": 2,
        "sender_transaction_count": 2,
        "receiver_age_days": 6,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    },
    "⚡ Electricity Bill Collect Request Scam (₹14,500 - High Risk)": {
        "transaction_amount": 14500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 19,
        "sender_transaction_count": 1,
        "receiver_age_days": 7,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 1
    },
    "🚨 Account Takeover & Geo-Mismatch (₹75,000 - High Risk)": {
        "transaction_amount": 75000.0,
        "transaction_type": "P2P",
        "transaction_hour": 3,
        "sender_transaction_count": 14,
        "receiver_age_days": 10,
        "is_new_receiver": 1,
        "location_mismatch": 1,
        "failed_attempts": 3,
        "device_change": 1,
        "suspicious_message": 1
    }
}


def render_shap_waterfall_chart(
    factors_inc: list,
    factors_dec: list,
    base_prob: float,
    final_prob: float
) -> go.Figure:
    """Render an interactive local waterfall attribution chart using Plotly."""
    features = []
    values = []
    text_labels = []

    # Sort and take top contributions
    all_factors = []
    for f in factors_inc:
        if isinstance(f, dict):
            all_factors.append((f.get("readable_name", str(f)), f.get("contribution", 0.1), "INCREASE"))
        else:
            all_factors.append((str(f)[:30], 0.1, "INCREASE"))
    for f in factors_dec:
        if isinstance(f, dict):
            all_factors.append((f.get("readable_name", str(f)), f.get("contribution", -0.1), "DECREASE"))
        else:
            all_factors.append((str(f)[:30], -0.1, "DECREASE"))

    all_factors.sort(key=lambda x: abs(x[1]), reverse=True)
    top_factors = all_factors[:6]

    names = [f[0][:30] for f in top_factors]
    conts = [f[1] for f in top_factors]
    colors = ["#ef4444" if c > 0 else "#10b981" for c in conts]

    fig = go.Figure(
        go.Bar(
            x=conts,
            y=names,
            orientation="h",
            marker=dict(color=colors),
            text=[f"{c:+.4f}" for c in conts],
            textposition="auto"
        )
    )
    fig.update_layout(
        title="<b>Local Feature Risk Impact (SHAP Attribution)</b>",
        xaxis_title="Impact on Fraud Log-Odds (Red = Increases Risk, Green = Reduces Risk)",
        yaxis_title="Feature Factor",
        height=320
    )
    apply_dark_theme_to_figure(fig)
    return fig


def render_transaction_page(detector: UPIFraudDetector) -> None:
    """Render the UPI Transaction Risk Analyzer page."""
    render_header(
        title="Transaction Risk Analyzer",
        subtitle="Simulate and evaluate pending UPI payment telemetry through the dual-signal ML engine",
        icon="⚡"
    )

    # Preset selection
    st.markdown("#### ⚡ Quick Preset Scenarios")
    selected_preset_name = st.selectbox(
        "Load a realistic transaction profile to test:",
        options=list(PRESETS.keys()),
        index=0,
        label_visibility="collapsed"
    )

    preset_data = PRESETS.get(selected_preset_name)

    st.markdown("---")
    st.markdown("#### 📝 Transaction Parameters")

    with st.form("transaction_input_form"):
        col1, col2 = st.columns(2)

        with col1:
            st.markdown("##### 💳 Payment & Counterparty Core")
            st.caption("Core financial parameters and recipient profile age")

            amount_val = preset_data["transaction_amount"] if preset_data else 2500.0
            amount = st.number_input(
                "Transaction Amount (₹)",
                min_value=1.0,
                max_value=1000000.0,
                value=float(amount_val),
                step=100.0,
                help="Amount intended to be transferred via UPI."
            )

            type_options = ["P2P", "P2M", "COLLECT_REQUEST"]
            default_type_idx = type_options.index(preset_data["transaction_type"]) if preset_data and preset_data["transaction_type"] in type_options else 0
            txn_type = st.selectbox(
                "Transaction Type / Channel",
                options=type_options,
                index=default_type_idx,
                help="P2P: Person to Person | P2M: Person to Merchant | COLLECT_REQUEST: Pull payment request initiated by recipient"
            )

            hour_val = preset_data["transaction_hour"] if preset_data else 15
            txn_hour = st.slider(
                "Transaction Hour (24-Hour Format)",
                min_value=0,
                max_value=23,
                value=int(hour_val),
                help="Time of day when the transfer is being initiated (0 = midnight, 12 = noon, 23 = 11 PM)."
            )

            sender_tx_val = preset_data["sender_transaction_count"] if preset_data else 3
            sender_tx_count = st.number_input(
                "Sender 24-Hour Velocity (Transaction Count)",
                min_value=0,
                max_value=100,
                value=int(sender_tx_val),
                help="Number of payments initiated by the sender account in the last 24 hours."
            )

            recv_age_val = preset_data["receiver_age_days"] if preset_data else 180
            receiver_age_days = st.number_input(
                "Receiver VPA Age (Days)",
                min_value=0,
                max_value=5000,
                value=int(recv_age_val),
                help="Number of days elapsed since the recipient Virtual Payment Address was registered."
            )

        with col2:
            st.markdown("##### 📡 Behavioral Anomaly Signals")
            st.caption("Device telemetry, location deviations, and contextual cues")

            is_new_val = bool(preset_data["is_new_receiver"]) if preset_data else False
            is_new_receiver = st.checkbox(
                "First-Time Recipient (New Receiver)",
                value=is_new_val,
                help="Check if sender has never previously sent funds to this beneficiary VPA."
            )

            loc_mismatch_val = bool(preset_data["location_mismatch"]) if preset_data else False
            location_mismatch = st.checkbox(
                "Location Mismatch Anomaly",
                value=loc_mismatch_val,
                help="Check if current device IP or cellular tower location deviates from routine user cluster."
            )

            dev_change_val = bool(preset_data["device_change"]) if preset_data else False
            device_change = st.checkbox(
                "Device Alteration / Recent SIM Swap",
                value=dev_change_val,
                help="Check if payment is initiated from a freshly provisioned device or recently altered IMEI/SIM."
            )

            susp_msg_val = bool(preset_data["suspicious_message"]) if preset_data else False
            suspicious_message = st.checkbox(
                "Suspicious Payment Note / Lure Words Present",
                value=susp_msg_val,
                help="Check if payment remark or accompanying SMS contains lottery, KYC, or bill threats."
            )

            fails_val = preset_data["failed_attempts"] if preset_data else 0
            failed_attempts = st.number_input(
                "Failed Auth Attempts in Session",
                min_value=0,
                max_value=10,
                value=int(fails_val),
                help="Number of unsuccessful PIN entries or authentication challenges prior to this attempt."
            )

        st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
        submit_btn = st.form_submit_button(
            "🛡️ ANALYZE TRANSACTION FOR FRAUD RISK",
            use_container_width=True
        )

    # Process Prediction
    if submit_btn:
        raw_txn = {
            "transaction_amount": amount,
            "transaction_type": txn_type,
            "transaction_hour": txn_hour,
            "sender_transaction_count": sender_tx_count,
            "receiver_age_days": receiver_age_days,
            "is_new_receiver": 1 if is_new_receiver else 0,
            "location_mismatch": 1 if location_mismatch else 0,
            "failed_attempts": failed_attempts,
            "device_change": 1 if device_change else 0,
            "suspicious_message": 1 if suspicious_message else 0
        }

        try:
            with st.spinner("Evaluating behavioral risk vectors and computing local SHAP attributions..."):
                result = detector.predict_transaction(raw_txn)

            # Record in session history
            ref_id = f"UPI-{datetime.now().strftime('%Y%m%d%H%M%S')}-{int(amount)}"
            history_item = {
                "reference_id": ref_id,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "amount": f"₹{amount:,.2f}",
                "transaction_type": txn_type,
                "fraud_probability": f"{result['prediction']['fraud_probability']*100:.2f}%",
                "risk_category": result["risk_assessment"]["risk_category"],
                "risk_score": result["risk_assessment"]["risk_score"],
                "domain_override": result["risk_assessment"]["domain_override_applied"],
                "recommendation": result["risk_assessment"]["recommended_action"]
            }

            if "transaction_history" not in st.session_state:
                st.session_state["transaction_history"] = []
            st.session_state["transaction_history"].append(history_item)

            # Render Results Display
            st.markdown("---")
            st.markdown("### 📋 Pre-Transaction Risk Assessment")

            # Risk Banner Card
            render_risk_banner(
                risk_category=result["risk_assessment"]["risk_category"],
                risk_score=result["risk_assessment"]["risk_score"],
                fraud_prob=result["prediction"]["fraud_probability"],
                alert_header=result["risk_assessment"]["alert_header"],
                domain_override=result["risk_assessment"]["domain_override_applied"]
            )

            # Probability and Scores Breakdown
            st.markdown("#### ⚖️ Probability & Threshold Calibration")
            prob_col1, prob_col2, prob_col3 = st.columns(3)
            with prob_col1:
                st.metric(
                    label="Fraud Likelihood",
                    value=f"{result['prediction']['fraud_probability']*100:.2f}%"
                )
                st.progress(min(1.0, max(0.0, result['prediction']['fraud_probability'])))
            with prob_col2:
                st.metric(
                    label="Legitimate Likelihood",
                    value=f"{result['prediction']['legitimate_probability']*100:.2f}%"
                )
                st.progress(min(1.0, max(0.0, result['prediction']['legitimate_probability'])))
            with prob_col3:
                st.metric(
                    label="Optimal Cutoff (τ)",
                    value="0.3000",
                    help="Optimized cutoff calibrated on holdout PR-AUC to maximize recall against financial scams."
                )
                st.caption("Classified as FRAUD if Probability ≥ 0.30")

            # Inbound Collect Request Alert
            if txn_type == "COLLECT_REQUEST":
                render_golden_rule_banner()

            # Active Suspicious Indicators
            st.markdown("#### 🔍 Active Risk Indicators")
            if result["risk_explanations"]:
                for idx, exp in enumerate(result["risk_explanations"], 1):
                    icon = "🚨" if result["risk_assessment"]["risk_category"] == "HIGH RISK" else "🔸"
                    st.markdown(f"- {icon} **Factor {idx}:** {exp}")
            else:
                st.markdown("✅ No anomalous behavioral triggers flagged.")

            # Explainable AI Local Attribution
            st.markdown("#### 🧠 Explainable AI: Feature Risk Decomposition")
            st.caption(f"Engine: {result.get('explainer_engine', 'TreeSHAP')} | Game-Theoretic Marginal Attribution")

            shap_fig = render_shap_waterfall_chart(
                factors_inc=result["factors_increasing_risk"],
                factors_dec=result["factors_decreasing_risk"],
                base_prob=0.0686,
                final_prob=result["prediction"]["fraud_probability"]
            )
            st.plotly_chart(shap_fig, use_container_width=True)

            # Recommended Action
            render_recommended_action(
                risk_category=result["risk_assessment"]["risk_category"],
                action_text=result["risk_assessment"]["recommended_action"]
            )

        except Exception as e:
            st.error(f"❌ Transaction Analysis Error: {str(e)}")

