"""
AI Scam Message Checker Page for Streamlit Dashboard.
Analyzes SMS messages, WhatsApp alerts, and payment remarks using TF-IDF NLP and regex heuristics.
"""

from typing import Optional
import streamlit as st

from src.services.message_analyzer import MessageAnalyzer
from src.ui.components import (
    render_header,
    render_risk_banner,
    render_recommended_action,
    render_golden_rule_banner
)

MESSAGE_PRESETS = {
    "Select a Sample Message...": "",
    "⚡ Electricity Bill Disconnection Alert": (
        "Dear consumer your electricity power will be disconnected tonight at 9:30 PM "
        "due to pending bill Rs. 14,500. Call electricity officer at 9876543210 immediately."
    ),
    "🎁 KBC Lottery Winner Lure": (
        "Congratulations! Your mobile number has won Rs 25,00,000 in KBC Lucky Draw 2026. "
        "To claim your cash prize directly in your account visit http://kbc-reward-claim.xyz"
    ),
    "🏦 Fake KYC Account Freeze Warning": (
        "Dear SBI Customer, your bank account is suspended due to incomplete KYC verification. "
        "Update your PAN and Aadhaar card immediately at http://sbi-kyc-portal.net to avoid permanent block."
    ),
    "💸 Cashback Collect Request (PIN Trap)": (
        "You have received a cashback reward of Rs 750. Please click to approve the collect request "
        "and enter your 6-digit UPI PIN to receive money in your bank account."
    ),
    "💻 Fake Tech Support Remote Control Trojan": (
        "Dear user, your recent UPI transfer failed. Install AnyDesk application from play store "
        "and share 9-digit code with our customer care executive to get immediate refund."
    ),
    "✅ Routine Bank Transaction Alert": (
        "Your A/C XX1234 was debited by Rs. 240.00 on 16-11-2026 at 14:15. Ref UPI/456789123. "
        "Available balance: Rs. 14,820. If not done by you, SMS BLOCK to 567676."
    )
}


def render_message_page(message_analyzer: MessageAnalyzer) -> None:
    """Render the AI Scam Message Checker page."""
    render_header(
        title="AI Scam Message Checker",
        subtitle="Analyze SMS messages, WhatsApp payment lures, and transaction remarks for social engineering",
        icon="💬"
    )

    # Persistent Golden Rule Security Reminder
    render_golden_rule_banner()

    # Presets selection
    st.markdown("#### ⚡ Quick Preset Threat Scenarios")
    selected_preset_key = st.selectbox(
        "Choose a representative phishing or scam lure to analyze:",
        options=list(MESSAGE_PRESETS.keys()),
        index=0,
        label_visibility="collapsed"
    )

    preset_text = MESSAGE_PRESETS.get(selected_preset_key, "")

    st.markdown("---")
    st.markdown("#### 📨 Enter Message Text or Transaction Remark")

    # Text area
    user_text = st.text_area(
        "Paste the SMS notification, WhatsApp forward, or UPI remark:",
        value=preset_text,
        height=130,
        placeholder="e.g. Your power will be cut tonight at 9:30 PM due to unpaid bill... Call 9876543210 immediately."
    )

    analyze_btn = st.button("🔍 ANALYZE MESSAGE FOR SCAM CUES", use_container_width=True)

    if analyze_btn:
        if not user_text.strip():
            st.warning("⚠️ Please enter or select a message to analyze.")
            return

        with st.spinner("Executing NLP vectorization, social engineering heuristic scan, and tactic classification..."):
            res = message_analyzer.analyze_message(user_text)

        st.markdown("---")
        st.markdown("### 📋 Phishing & Social Engineering Assessment")

        # Risk Banner
        render_risk_banner(
            risk_category=res["risk_tier"],
            risk_score=res["scam_probability"] * 100.0,
            fraud_prob=res["scam_probability"],
            alert_header=f"Classification: {res['predicted_category']}",
            domain_override=res.get("domain_override_triggered", False)
        )

        # Telemetry metrics row
        st.markdown("#### 🔍 Threat Vector Decomposition")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(
                label="Scam Probability",
                value=f"{res['scam_probability']*100:.1f}%"
            )
            st.progress(min(1.0, max(0.0, res["scam_probability"])))
        with col2:
            st.metric(
                label="Identified Threat Category",
                value=res["predicted_category"]
            )
            st.caption(f"Engine: {res.get('engine_used', 'NLP Classifier')}")
        with col3:
            st.metric(
                label="Risk Tier",
                value=res["risk_tier"]
            )
            st.caption("Classified using holdout-calibrated risk thresholds")

        # Specific threat vector badges
        if res.get("detected_tactics"):
            st.markdown("##### 🏷️ Detected Social Engineering Tactics")
            tags_html = " ".join([f'<span class="cyber-tag" style="border-color: #ef4444; color: #f87171;">⚠️ {t}</span>' for t in res["detected_tactics"]])
            st.markdown(tags_html, unsafe_allow_html=True)

        if res.get("matched_keywords"):
            st.markdown("##### 🔑 Matched High-Risk Keywords")
            kw_html = " ".join([f'<span class="cyber-tag">🔍 {kw}</span>' for kw in res["matched_keywords"][:8]])
            st.markdown(kw_html, unsafe_allow_html=True)

        # Golden rule trigger if PIN theft is suspected
        if "UPI PIN / Credential Theft" in res.get("detected_tactics", []) or res.get("domain_override_triggered", False):
            render_golden_rule_banner()

        # Reasons
        st.markdown("#### 📑 AI Threat Explanations")
        for idx, reason in enumerate(res.get("reasons", []), 1):
            st.markdown(f"- 🔸 **Factor {idx}:** {reason}")

        # Recommendations
        st.markdown("#### 🛡️ Actionable Safety Recommendations")
        for rec in res.get("recommendations", []):
            render_recommended_action(
                risk_category=res["risk_tier"],
                action_text=rec
            )

        st.caption(f"Notice: {res.get('disclaimer', '')}")

