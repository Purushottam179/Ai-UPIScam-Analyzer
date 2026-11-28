"""
UPI QR Code Fraud Inspector Streamlit Page.

Provides interactive decoding, parameter inspection, and fraud classification
for UPI payment QR codes.
"""

from typing import Dict, Any, Optional
import streamlit as st
import numpy as np
from PIL import Image

from src.services.qr_scanner import UPIQRScanner
from src.services.vernacular_service import VernacularWarningService
from src.ui.components import render_header, render_risk_banner, render_golden_rule_banner

QR_PRESETS = {
    "Select a realistic QR sample...": None,
    "☕ Routine Merchant Tea Stall (Safe - ₹40)": "upi://pay?pa=chaiwala@okaxis&pn=Sharma%20Tea%20Stall&mc=5812&cu=INR",
    "⚡ Fake Electricity Bill Disconnection QR (High Risk - ₹14,500)": "upi://pay?pa=electricity.bill.desk@ybl&pn=Electricity%20Department&am=14500.00&tn=Immediate%20Payment%20Cutoff&cu=INR",
    "🎁 Fake Cashback / Lottery Claim Trap (Critical - ₹8,500)": "upi://pay?pa=refund.desk.fast@paytm&pn=GooglePay%20Rewards&am=8500.00&tn=Claim%20Cashback%20Prize&cu=INR",
    "🚨 Pre-Authorized Amount Siphon (Critical - ₹50,000)": "upi://pay?pa=mule.transit@ibl&pn=Customer%20Care%20Support&am=50000.00&tn=KYC%20Verification&cu=INR"
}


def render_qr_page() -> None:
    """Render the UPI QR Code Security Analysis page."""
    render_header(
        title="UPI QR Code Fraud Inspector",
        subtitle="Decode, deconstruct, and verify UPI QR codes to detect hidden amount siphons, mule VPAs, and fake merchant impersonation.",
        icon="📷"
    )

    render_golden_rule_banner()
    scanner = UPIQRScanner()

    # 1. Preset Selector Toolbar
    st.markdown("#### ⚡ Quick Preset QR Scenarios")
    preset_choice = st.selectbox(
        "Load a sample QR payload:",
        options=list(QR_PRESETS.keys()),
        index=0,
        label_visibility="collapsed"
    )
    selected_preset_uri = QR_PRESETS.get(preset_choice)

    st.markdown("---")
    st.markdown("#### 📥 Inspect QR Code")

    tab_input1, tab_input2 = st.tabs(["🔤 Paste UPI URI / Payload", "🖼️ Upload QR Image File"])

    raw_payload_to_test = None

    with tab_input1:
        default_text = selected_preset_uri or "upi://pay?pa=merchant@okaxis&pn=Store%20Merchant&cu=INR"
        payload_input = st.text_area(
            "UPI URI String:",
            value=default_text,
            height=85,
            help="Raw UPI payment string starting with 'upi://pay?...'"
        )
        if st.button("🛡️ ANALYZE UPI QR PAYLOAD", key="btn_analyze_text_qr", use_container_width=True):
            raw_payload_to_test = payload_input.strip()

    with tab_input2:
        uploaded_file = st.file_uploader(
            "Upload QR Code Image (.png, .jpg, .jpeg):",
            type=["png", "jpg", "jpeg"]
        )
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded QR Code", width=220)
            img_array = np.array(image.convert("RGB"))
            if st.button("🔍 SCAN & DECODE QR IMAGE", key="btn_scan_img_qr", use_container_width=True):
                raw_payload_to_test = img_array

    # 2. Evaluation Results
    if raw_payload_to_test is not None:
        result = scanner.analyze_qr_code(raw_payload_to_test)

        st.markdown("---")
        st.markdown("### 📋 QR Security Assessment Results")

        tier = result["risk_tier"]
        tier_col = "#ef4444" if "CRITICAL" in tier else ("#f59e0b" if "SUSPICIOUS" in tier else "#10b981")

        st.markdown(
            f"""
            <div style="background-color: #131d33; border: 2px solid {tier_col}; border-radius: 8px; padding: 1.1rem; margin-bottom: 1.25rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.5rem;">
                    <div>
                        <div style="font-weight: 800; font-size: 1.2rem; color: {tier_col};">{result['alert_header']}</div>
                        <div style="color: #94a3b8; font-size: 0.88rem; margin-top: 0.2rem;">Confidence Score: <strong>{result['risk_score']}%</strong> &bull; Risk Category: <strong>{tier}</strong></div>
                    </div>
                    <span style="background-color: {tier_col}; color: white; padding: 0.35rem 0.8rem; border-radius: 6px; font-weight: 800; font-size: 0.85rem;">
                        {tier}
                    </span>
                </div>
                <div style="margin-top: 0.75rem; font-size: 0.9rem; color: #f8fafc; line-height: 1.4;">
                    <strong>Recommended Action:</strong> {result['recommended_action']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Spoken warning button in vernacular
        st.markdown(VernacularWarningService.generate_speech_button_html("hi"), unsafe_allow_html=True)

        col_p1, col_p2 = st.columns(2)

        with col_p1:
            st.markdown("#### 🧩 Deconstructed QR Parameters")
            parsed = result["parsed_data"]
            st.markdown(
                f"""
                <div style="background-color: #0f172a; border: 1px solid #1e293b; border-radius: 8px; padding: 0.9rem; font-size: 0.85rem;">
                    <div style="margin-bottom: 0.4rem;"><strong>Payee VPA:</strong> <code>{parsed.get('vpa') or 'None'}</code></div>
                    <div style="margin-bottom: 0.4rem;"><strong>Display Name:</strong> <code>{parsed.get('payee_name') or 'None'}</code></div>
                    <div style="margin-bottom: 0.4rem;"><strong>Pre-Set Amount:</strong> <code>{'₹' + str(parsed.get('amount')) if parsed.get('amount') else 'User Enters Amount'}</code></div>
                    <div style="margin-bottom: 0.4rem;"><strong>Merchant Code (MCC):</strong> <code>{parsed.get('merchant_code') or 'Not Present (P2P Rail)'}</code></div>
                    <div style="margin-bottom: 0.4rem;"><strong>Transaction Note:</strong> <code>{parsed.get('transaction_note') or 'None'}</code></div>
                    <div><strong>Raw URI:</strong> <code style="word-break: break-all;">{result.get('raw_payload')}</code></div>
                </div>
                """,
                unsafe_allow_html=True
            )

        with col_p2:
            st.markdown("#### 🚨 Identified Threat Vectors")
            patterns = result.get("detected_patterns", [])
            if patterns:
                for p in patterns:
                    st.markdown(f"- ⛔ **{p}**")
            else:
                st.success("✅ No suspicious payment indicators or amount tampering detected.")
