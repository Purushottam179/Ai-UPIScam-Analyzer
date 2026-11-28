"""
UPI Payment Simulator Page for Streamlit Dashboard.
Interactive pre-payment simulator demonstrating real-time fraud warning nudges,
cancellation workflows, and educational simulated confirmations.
"""

from typing import Dict, Any, Optional
import streamlit as st

from src.services.simulator import UPISimulatorService
from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer
from src.ui.components import (
    render_header,
    render_risk_banner,
    render_recommended_action,
    render_golden_rule_banner
)

SIMULATOR_PRESETS = {
    "Choose a Realistic Scenario Preset...": None,
    "⚡ Electricity Bill Disconnection Scam (High Risk)": {
        "receiver_name": "State Electricity Billing Cell",
        "receiver_upi_id": "urgent.power.bill@okaxis",
        "transaction_amount": 14500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 20,
        "is_new_receiver": True,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Your electricity power will be disconnected at 9:30 PM due to unpaid bill. Pay immediately."
    },
    "🎁 KBC Lottery / Lucky Prize Winner (High Risk)": {
        "receiver_name": "KBC Prize Distribution Helpdesk",
        "receiver_upi_id": "kbc.prize.claim2026@ybl",
        "transaction_amount": 2500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 15,
        "is_new_receiver": True,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Congratulations! Enter your UPI PIN to claim Rs 25,00,000 cash reward directly in bank account."
    },
    "☕ Morning Chai at Sharma Cafe (Safe Routine)": {
        "receiver_name": "Sharma Tea Stall & Bakers",
        "receiver_upi_id": "sharmacafe@paytm",
        "transaction_amount": 60.0,
        "transaction_type": "P2M",
        "transaction_hour": 9,
        "is_new_receiver": False,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Chai and biscuits"
    },
    "👥 Friend Dinner Split (Safe Routine)": {
        "receiver_name": "Rohan Gupta",
        "receiver_upi_id": "rohan.gupta@okhdfcbank",
        "transaction_amount": 750.0,
        "transaction_type": "P2P",
        "transaction_hour": 21,
        "is_new_receiver": False,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Dinner bill split"
    },
    "🌙 Late-Night Transfer to New Contact (Medium Risk)": {
        "receiver_name": "Unknown Contact",
        "receiver_upi_id": "fast.transfer99@axl",
        "transaction_amount": 4200.0,
        "transaction_type": "P2P",
        "transaction_hour": 2,
        "is_new_receiver": True,
        "device_change": False,
        "location_mismatch": False,
        "failed_attempts": 0,
        "payment_message": "Urgent transfer requested"
    }
}


def render_simulator_page(
    detector: UPIFraudDetector,
    message_analyzer: MessageAnalyzer
) -> None:
    """Render the interactive UPI Payment Simulator."""
    render_header(
        title="UPI Payment Simulator",
        subtitle="Simulate real-world payment scenarios and experience pre-transaction fraud warning nudges",
        icon="💳"
    )

    # Initialize simulation workflow state
    if "sim_stage" not in st.session_state:
        st.session_state["sim_stage"] = "INPUT"
    if "sim_assessment" not in st.session_state:
        st.session_state["sim_assessment"] = None
    if "sim_decision" not in st.session_state:
        st.session_state["sim_decision"] = None

    service = UPISimulatorService(detector, message_analyzer)

    # Stage 3: COMPLETED RESULT SCREEN
    if st.session_state["sim_stage"] == "COMPLETED":
        render_completed_screen(st.session_state["sim_assessment"], st.session_state["sim_decision"])
        return

    # Stage 2: PRE-PAYMENT WARNING REVIEW SCREEN
    if st.session_state["sim_stage"] == "WARNING_SCREEN":
        render_warning_screen(service, st.session_state["sim_assessment"])
        return

    # Stage 1: PAYMENT INPUT INTERFACE
    render_input_form(service)


def render_input_form(service: UPISimulatorService) -> None:
    """Render the realistic payment input interface."""
    # Important Security Guardrail Banner
    st.markdown(
        """
        <div style="background: rgba(6, 182, 212, 0.08); border-left: 4px solid #06b6d4; border-radius: 8px; padding: 0.85rem 1.25rem; margin-bottom: 1.5rem;">
            <div style="color: #67e8f9; font-weight: 700; font-size: 0.9rem;">🔒 Educational Simulation Environment</div>
            <div style="color: #cbd5e1; font-size: 0.85rem; margin-top: 0.2rem;">
                This simulator demonstrates real-time AI security nudges. 
                <strong>Never enter real banking passwords, OTPs, or your UPI PIN.</strong> 
                No real payment network is contacted.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Preset dropdown
    st.markdown("#### ⚡ Quick Scenario Presets")
    selected_preset_key = st.selectbox(
        "Load a realistic simulated payment scenario:",
        options=list(SIMULATOR_PRESETS.keys()),
        index=0,
        label_visibility="collapsed"
    )
    preset = SIMULATOR_PRESETS.get(selected_preset_key)

    st.markdown("---")
    st.markdown("#### 📱 Enter Payment Details")

    with st.form("upi_payment_form"):
        col1, col2 = st.columns(2)

        with col1:
            name_val = preset["receiver_name"] if preset else "Sharma Cafe"
            receiver_name = st.text_input(
                "Beneficiary / Payee Name",
                value=name_val,
                placeholder="e.g. Ramesh Kumar or Sharma Cafe",
                help="The display name of the recipient."
            )

            upi_val = preset["receiver_upi_id"] if preset else "sharmacafe@paytm"
            receiver_upi_id = st.text_input(
                "Receiver UPI ID (Virtual Payment Address)",
                value=upi_val,
                placeholder="e.g. merchant@okaxis",
                help="Example fictional UPI ID in the format username@bank."
            )

            amount_val = preset["transaction_amount"] if preset else 150.0
            amount = st.number_input(
                "Payment Amount (₹)",
                min_value=1.0,
                max_value=1000000.0,
                value=float(amount_val),
                step=50.0,
                help="Amount to be transferred."
            )

            type_opts = ["P2M", "P2P", "COLLECT_REQUEST"]
            default_idx = type_opts.index(preset["transaction_type"]) if preset and preset["transaction_type"] in type_opts else 0
            txn_type = st.selectbox(
                "Transaction Rail Type",
                options=type_opts,
                index=default_idx,
                help="P2M: Store/Merchant | P2P: Person to Person | COLLECT_REQUEST: Recipient requesting money from you"
            )

        with col2:
            hour_val = preset["transaction_hour"] if preset else 14
            txn_hour = st.slider(
                "Time of Initiation (Hour: 0 - 23)",
                min_value=0,
                max_value=23,
                value=int(hour_val),
                help="Time of day when the transfer is requested."
            )

            is_new_val = bool(preset["is_new_receiver"]) if preset else False
            is_new_receiver = st.checkbox(
                "First-Time Recipient (New Receiver VPA)",
                value=is_new_val,
                help="Check if you have never sent money to this beneficiary before."
            )

            dev_change_val = bool(preset["device_change"]) if preset else False
            device_change = st.checkbox(
                "Recent Device Alteration / SIM Swap",
                value=dev_change_val,
                help="Check if this payment is initiated from a recently switched phone or altered SIM."
            )

            loc_val = bool(preset["location_mismatch"]) if preset else False
            location_mismatch = st.checkbox(
                "Location Mismatch Anomaly",
                value=loc_val,
                help="Check if current network cluster differs from routine user locations."
            )

            fail_val = preset["failed_attempts"] if preset else 0
            failed_attempts = st.number_input(
                "Failed Auth Attempts in Session",
                min_value=0,
                max_value=5,
                value=int(fail_val),
                help="Prior failed authentication challenges in this session."
            )

        # Optional Message Text
        msg_val = preset["payment_message"] if preset else ""
        payment_message = st.text_area(
            "Optional Payment Note / Accompanying SMS Message",
            value=msg_val,
            placeholder="e.g. Enter your PIN to claim cashback, or electricity bill pending...",
            help="Any text note in the UPI request or accompanying SMS alert sent to the user."
        )

        submit_btn = st.form_submit_button(
            "🔍 ANALYZE BEFORE PAYMENT",
            use_container_width=True
        )

    if submit_btn:
        raw_input = {
            "receiver_name": receiver_name,
            "receiver_upi_id": receiver_upi_id,
            "transaction_amount": amount,
            "transaction_type": txn_type,
            "transaction_hour": txn_hour,
            "is_new_receiver": is_new_receiver,
            "device_change": device_change,
            "location_mismatch": location_mismatch,
            "failed_attempts": failed_attempts,
            "payment_message": payment_message
        }

        try:
            with st.spinner("Conducting real-time behavioral analysis and scam message verification..."):
                assessment = service.analyze_simulation(raw_input)

            st.session_state["sim_assessment"] = assessment
            st.session_state["sim_stage"] = "WARNING_SCREEN"
            st.rerun()

        except Exception as e:
            st.error(f"❌ Input Validation Error: {str(e)}")


def render_warning_screen(
    service: UPISimulatorService,
    assessment: Dict[str, Any]
) -> None:
    """Render the pre-payment cognitive warning screen with Cancel and Proceed actions."""
    st.markdown("### ⚠️ Pre-Payment AI Advisory Screen")
    st.markdown(
        "Review the automated fraud and anomaly evaluation below before authorizing this simulated payment."
    )

    risk_cat = assessment["risk_category"]
    risk_score = assessment["risk_score"]
    fraud_prob = assessment["fraud_probability"]
    override = assessment["domain_override"]

    # Banner Warning Display
    render_risk_banner(
        risk_category=risk_cat,
        risk_score=risk_score,
        fraud_prob=fraud_prob,
        alert_header=assessment["banner_warning"],
        domain_override=override
    )

    # Receiver and Amount Context Card
    st.markdown(
        f"""
        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.25rem 1.5rem; margin-bottom: 1.25rem;">
            <div style="display: flex; justify-content: space-between; align-items: baseline;">
                <div>
                    <div style="font-size: 0.8rem; color: #9ca3af; text-transform: uppercase;">Beneficiary / Payee:</div>
                    <div style="font-size: 1.25rem; font-weight: 700; color: #f9fafb;">{assessment['receiver_name']}</div>
                    <div style="font-size: 0.85rem; color: #06b6d4; font-family: monospace;">{assessment['receiver_upi_id']}</div>
                </div>
                <div style="text-align: right;">
                    <div style="font-size: 0.8rem; color: #9ca3af; text-transform: uppercase;">Simulated Amount:</div>
                    <div style="font-size: 1.5rem; font-weight: 800; color: #f9fafb;">₹{assessment['transaction_amount']:,.2f}</div>
                    <span class="cyber-tag">{assessment['transaction_type']}</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Golden Rule Reminder if Collect Request
    if assessment["transaction_type"] == "COLLECT_REQUEST" or override:
        render_golden_rule_banner()

    # Active Risk Indicators
    st.markdown("#### 🚨 Identified Warning Indicators")
    if assessment["suspicious_indicators"]:
        for idx, ind in enumerate(assessment["suspicious_indicators"], 1):
            bullet_icon = "⛔" if "HIGH" in str(risk_cat).upper() else "⚠️"
            st.markdown(f"- {bullet_icon} **Indicator {idx}:** {ind}")
    else:
        st.markdown("✅ No major anomalous behavioral or social engineering indicators flagged.")

    # Recommended Action
    render_recommended_action(risk_cat, assessment["recommended_action"])

    st.markdown("---")
    st.markdown("#### 🎯 Simulated User Confirmation")
    st.caption("Demonstration only. Choose your action to experience the simulated client workflow.")

    btn_col1, btn_col2 = st.columns(2)

    with btn_col1:
        if st.button("❌ CANCEL TRANSACTION (Recommended)", use_container_width=True):
            # Save cancellation to history
            record = service.create_history_record(assessment, "Cancelled")
            if "transaction_history" not in st.session_state:
                st.session_state["transaction_history"] = []
            st.session_state["transaction_history"].append(record)

            st.session_state["sim_decision"] = "Cancelled"
            st.session_state["sim_stage"] = "COMPLETED"
            st.rerun()

    with btn_col2:
        if st.button("💳 PROCEED WITH SIMULATED PAYMENT", use_container_width=True):
            # Save proceeding decision to history
            record = service.create_history_record(assessment, "Simulated Payment")
            if "transaction_history" not in st.session_state:
                st.session_state["transaction_history"] = []
            st.session_state["transaction_history"].append(record)

            st.session_state["sim_decision"] = "Simulated Payment"
            st.session_state["sim_stage"] = "COMPLETED"
            st.rerun()


def render_completed_screen(
    assessment: Dict[str, Any],
    decision: str
) -> None:
    """Render the post-decision outcome screen."""
    if decision == "Cancelled":
        st.markdown(
            f"""
            <div style="background: rgba(16, 185, 129, 0.08); border: 2px solid #10b981; border-radius: 14px; padding: 2rem; text-align: center; margin: 1.5rem 0;">
                <div style="font-size: 3rem; margin-bottom: 0.5rem;">🛡️</div>
                <h2 style="color: #34d399; margin-bottom: 0.5rem;">Transaction Cancelled Successfully</h2>
                <p style="color: #e5e7eb; font-size: 1.05rem; max-width: 600px; margin: 0 auto 1.5rem auto;">
                    <strong>Zero funds were deducted.</strong> You successfully heeded the pre-payment cognitive warning 
                    and avoided authorizing a potentially fraudulent UPI transfer of <strong>₹{assessment['transaction_amount']:,.2f}</strong>.
                </p>
                <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem; max-width: 450px; margin: 0 auto; text-align: left; font-size: 0.85rem; color: #9ca3af;">
                    <div>• Reference: <strong style="color: #f3f4f6;">{assessment['simulation_id']}</strong></div>
                    <div>• Payee: <strong style="color: #f3f4f6;">{assessment['receiver_name']}</strong> ({assessment['receiver_upi_id']})</div>
                    <div>• Risk Level Avoided: <strong style="color: #f87171;">{assessment['risk_category']}</strong></div>
                    <div>• Time of Action: <strong style="color: #f3f4f6;">{assessment['timestamp']}</strong></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        # Proceeded with Simulated Payment
        is_risky = "HIGH" in str(assessment["risk_category"]).upper() or "MEDIUM" in str(assessment["risk_category"]).upper()
        warning_box = (
            f"""
            <div style="background: rgba(239, 68, 68, 0.12); border-left: 4px solid #ef4444; border-radius: 8px; padding: 1rem; margin-top: 1.25rem; text-align: left;">
                <strong style="color: #f87171;">⚠️ Educational Security Takeaway:</strong>
                <p style="color: #fecaca; margin: 0.25rem 0 0 0; font-size: 0.9rem;">
                    In an authentic banking environment, proceeding with this transfer would have permanently and irreversibly 
                    debited ₹{assessment['transaction_amount']:,.2f} to a high-risk or fraudulent recipient. 
                    Unlike credit cards, UPI offers no automated chargebacks once an MPIN is entered.
                </p>
            </div>
            """
            if is_risky else ""
        )

        st.markdown(
            f"""
            <div style="background: rgba(59, 130, 246, 0.08); border: 2px solid #3b82f6; border-radius: 14px; padding: 2rem; text-align: center; margin: 1.5rem 0;">
                <div style="font-size: 3rem; margin-bottom: 0.5rem;">✅</div>
                <h2 style="color: #60a5fa; margin-bottom: 0.5rem;">Simulated Payment Completed</h2>
                <p style="color: #e5e7eb; font-size: 1.05rem; max-width: 600px; margin: 0 auto 1rem auto;">
                    Simulated transfer of <strong>₹{assessment['transaction_amount']:,.2f}</strong> to 
                    <strong>{assessment['receiver_name']}</strong> was logged.
                </p>
                <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem; max-width: 450px; margin: 0 auto; text-align: left; font-size: 0.85rem; color: #9ca3af;">
                    <div>• Simulated Ref: <strong style="color: #f3f4f6;">{assessment['simulation_id']}</strong></div>
                    <div>• Payee UPI: <strong style="color: #06b6d4;">{assessment['receiver_upi_id']}</strong></div>
                    <div>• Assessed Risk Tier: <strong style="color: #f3f4f6;">{assessment['risk_category']}</strong></div>
                    <div>• Status: <strong style="color: #34d399;">SIMULATED_AUTH_SUCCESS</strong></div>
                </div>
                {warning_box}
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)
    if st.button("🔄 SIMULATE ANOTHER PAYMENT", use_container_width=True):
        st.session_state["sim_stage"] = "INPUT"
        st.session_state["sim_assessment"] = None
        st.session_state["sim_decision"] = None
        st.rerun()

