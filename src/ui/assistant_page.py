"""
AI Fraud Intelligence Assistant Streamlit Page.

Provides an interactive natural-language chat interface for explaining transaction risks,
unraveling TreeSHAP attributions, diagnosing social engineering tactics, and summarizing
forensic case dossiers from SQLite.
"""

from typing import Dict, Any, List, Optional
import os
from pathlib import Path
from datetime import datetime
import streamlit as st

from src.services.fraud_assistant import FraudAssistant
from src.services.case_database import CaseDatabase
from src.ui.components import render_header, render_metric_card


@st.cache_resource
def get_fraud_assistant() -> FraudAssistant:
    """Initialize and cache the FraudAssistant singleton."""
    return FraudAssistant()


def _init_chat_session_state() -> None:
    """Initialize conversation history in Streamlit session state."""
    if "assistant_messages" not in st.session_state:
        st.session_state["assistant_messages"] = [
            {
                "role": "assistant",
                "content": (
                    "👋 **Hello! I am your AI Fraud Intelligence Assistant.**\n\n"
                    "I can help you understand model risk scores, explain why a transaction was flagged, "
                    "break down social engineering scam tactics, or summarize your investigation cases.\n\n"
                    "Select an active transaction or case from the selectors above, or click any of the suggested questions below to get started!"
                ),
                "timestamp": datetime.now().strftime("%H:%M:%S"),
                "engine_mode": "SYSTEM_GREETING"
            }
        ]

    if "assistant_selected_txn_idx" not in st.session_state:
        st.session_state["assistant_selected_txn_idx"] = None

    if "assistant_selected_case_id" not in st.session_state:
        st.session_state["assistant_selected_case_id"] = None


def render_assistant_page() -> None:
    """Main rendering entry point for the AI Fraud Assistant."""
    # 1. Header & Engine Mode
    render_header(
        title="AI Fraud Intelligence Assistant",
        subtitle="Interactive natural-language assistance for transaction risk explanations, scam mechanics, and case summaries."
    )

    _init_chat_session_state()
    assistant = get_fraud_assistant()
    engine_status = assistant.get_engine_status()

    # Engine Status Pill
    mode_icon = "🤖" if engine_status["is_external_llm"] else "⚡"
    st.markdown(
        f"""
        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 0.6rem 1rem; margin-bottom: 1rem; display: flex; justify-content: space-between; align-items: center;">
            <div style="font-size: 0.85rem; color: #e5e7eb;">
                <span style="margin-right: 0.5rem;">{mode_icon}</span>
                <strong>Active Engine:</strong> <span style="color: #06b6d4;">{engine_status['mode_label']}</span>
            </div>
            <div style="font-size: 0.75rem; color: #9ca3af;">
                Zero-Cost Deterministic Grounding &bull; Cloud Grounding via Gemini
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 2. Gemini API Connection Management Panel
    current_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
    is_connected = bool(current_key)

    with st.expander("🔑 Google Gemini API Cloud Connection (Optional)", expanded=not is_connected):
        st.markdown(
            """
            Connect your **Google Gemini API Key** to enable live cloud LLM conversational intelligence.
            When connected, the assistant generates natural-language explanations grounded in forensic telemetry.
            *(If no API key is set, the assistant operates 100% offline using the built-in deterministic forensic rules engine).*
            """
        )
        col_g1, col_g2 = st.columns([3, 1])
        with col_g1:
            api_key_input = st.text_input(
                "Gemini API Key:",
                value=current_key,
                type="password",
                placeholder="AIzaSy...",
                help="Get a free Gemini API key from https://aistudio.google.com/"
            )
        with col_g2:
            st.markdown("<div style='height: 1.7rem;'></div>", unsafe_allow_html=True)
            connect_btn = st.button("🔌 Connect Gemini API", key="btn_connect_gemini", use_container_width=True)

        if connect_btn:
            key_clean = api_key_input.strip()
            if key_clean:
                os.environ["GEMINI_API_KEY"] = key_clean
                st.session_state["gemini_api_key"] = key_clean

                # Persist to .env file
                env_path = Path(__file__).resolve().parent.parent.parent / ".env"
                try:
                    lines = []
                    if env_path.exists():
                        with open(env_path, "r", encoding="utf-8") as f:
                            lines = [line for line in f.readlines() if not line.startswith("GEMINI_API_KEY=")]
                    lines.append(f"GEMINI_API_KEY={key_clean}\n")
                    with open(env_path, "w", encoding="utf-8") as f:
                        f.writelines(lines)
                except Exception:
                    pass

                # Clear cache and refresh assistant
                get_fraud_assistant.clear()
                st.success("✅ Google Gemini API key connected successfully! Mode upgraded to External LLM.")
                st.rerun()
            else:
                st.warning("⚠️ Please enter a valid Gemini API key.")

        if is_connected:
            col_d1, col_d2 = st.columns([1, 3])
            with col_d1:
                if st.button("❌ Disconnect / Use Offline Engine", key="btn_disconnect_gemini"):
                    if "GEMINI_API_KEY" in os.environ:
                        del os.environ["GEMINI_API_KEY"]
                    if "gemini_api_key" in st.session_state:
                        del st.session_state["gemini_api_key"]
                    get_fraud_assistant.clear()
                    st.info("Reverted to offline local forensic engine.")
                    st.rerun()

    # 3. Context Selectors Toolbar
    with st.expander("🎯 Active Forensic Context Selectors (Optional)", expanded=True):
        col_ctx1, col_ctx2 = st.columns(2)

        # Context 1: Transactions (from monitoring stream or history)
        available_txns = []
        # Pull from Live Monitoring
        for t in st.session_state.get("monitoring_history", []):
            available_txns.append(t)
        # Pull from payment simulator history
        for t in st.session_state.get("transaction_history", []):
            available_txns.append(t)

        with col_ctx1:
            st.markdown("##### 💳 Active Transaction Context")
            if available_txns:
                txn_options = ["None (General Inquiries)"] + [
                    f"{t.get('transaction_id', t.get('reference_id', 'TXN'))} | ₹{t.get('transaction_amount', t.get('amount', 0)):,.2f} | {t.get('receiver_name', 'Payee')} ({t.get('risk_category', 'TIER')})"
                    for t in available_txns
                ]
                sel_txn_idx = st.selectbox(
                    "Link conversation to a specific transaction:",
                    options=range(len(txn_options)),
                    format_func=lambda i: txn_options[i],
                    key="sel_txn_dropdown"
                )
                selected_txn = available_txns[sel_txn_idx - 1] if sel_txn_idx > 0 else None
            else:
                st.caption("No monitored transactions in active session. Using general knowledge base.")
                selected_txn = None

        # Context 2: Investigation Cases (from SQLite)
        with col_ctx2:
            st.markdown("##### 📁 Active Investigation Case Context")
            db = CaseDatabase()
            cases_list = db.list_cases()
            if cases_list:
                case_options = ["None (General Inquiries)"] + [
                    f"{c['case_id']} | Txn: {c['transaction_id']} | {c['status']} ({c['priority']})"
                    for c in cases_list
                ]
                sel_case_idx = st.selectbox(
                    "Link conversation to an investigation case:",
                    options=range(len(case_options)),
                    format_func=lambda i: case_options[i],
                    key="sel_case_dropdown"
                )
                selected_case = cases_list[sel_case_idx - 1] if sel_case_idx > 0 else None
            else:
                st.caption("No investigation cases currently in database. You can register cases in the '📁 Fraud Investigation Center'.")
                selected_case = None

    # Context Card Banner if active
    if selected_txn or selected_case:
        info_parts = []
        if selected_txn:
            tid = selected_txn.get("transaction_id", selected_txn.get("reference_id", "TXN"))
            cat = selected_txn.get("risk_category", "TIER")
            info_parts.append(f"Linked Txn: **{tid}** (`{cat}`)")
        if selected_case:
            info_parts.append(f"Linked Case: **{selected_case['case_id']}** (`{selected_case['status']}`)")

        st.markdown(
            f"<div style='font-size: 0.8rem; background-color: #1e1b4b; border-left: 3px solid #6366f1; padding: 0.4rem 0.8rem; margin-bottom: 0.75rem; border-radius: 4px; color: #c7d2fe;'>📌 Active Context: {' &bull; '.join(info_parts)}</div>",
            unsafe_allow_html=True
        )

    # 3. Suggested Questions Pills
    st.markdown("##### 💡 Suggested Questions")
    s_col1, s_col2, s_col3 = st.columns(3)

    suggested_q = None
    with s_col1:
        if st.button("Why was this transaction classified as high risk?", use_container_width=True):
            suggested_q = "Why was this transaction classified as high risk?"
        if st.button("Explain the latest high-risk transaction.", use_container_width=True):
            suggested_q = "Explain the latest high-risk transaction."
        if st.button("How does the fraud detection model work?", use_container_width=True):
            suggested_q = "How does the fraud detection model work?"

    with s_col2:
        if st.button("Is this transaction safe to proceed with?", use_container_width=True):
            suggested_q = "Is this transaction safe to proceed with?"
        if st.button("What are the warning signs of a fake KYC scam?", use_container_width=True):
            suggested_q = "What are the warning signs of a fake KYC scam?"
        if st.button("Why is scanning an unknown QR code risky?", use_container_width=True):
            suggested_q = "Why is sending money after scanning an unknown QR code risky?"

    with s_col3:
        if st.button("Which suspicious patterns are most common?", use_container_width=True):
            suggested_q = "Which suspicious patterns are most common in my dataset?"
        if st.button("Summarize my open investigation cases.", use_container_width=True):
            suggested_q = "Summarize my open investigation cases."
        if st.button("How can I protect myself from UPI scams?", use_container_width=True):
            suggested_q = "How can I protect myself from UPI scams?"

    # Clear chat button
    c_btn1, c_btn2 = st.columns([5, 1])
    with c_btn2:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state["assistant_messages"] = []
            st.rerun()

    st.markdown("---")

    # 4. Render Conversation History
    for msg in st.session_state["assistant_messages"]:
        role = msg["role"]
        with st.chat_message(role):
            st.markdown(msg["content"])
            if "timestamp" in msg:
                st.caption(f"{msg.get('engine_mode', '')} &bull; {msg['timestamp']}")

    # 5. Handle Input (either from suggested button or chat input)
    user_input = st.chat_input("Ask a question about fraud predictions, patterns, or cases...")
    active_prompt = suggested_q or user_input

    if active_prompt:
        # Append user message
        st.session_state["assistant_messages"].append({
            "role": "user",
            "content": active_prompt,
            "timestamp": datetime.now().strftime("%H:%M:%S")
        })

        # Run assistant
        with st.spinner("Analyzing forensic evidence & synthesizing guidance..."):
            response_payload = assistant.ask(
                user_message=active_prompt,
                active_transaction=selected_txn,
                active_case=selected_case,
                history_transactions=available_txns
            )

        # Append assistant message
        st.session_state["assistant_messages"].append({
            "role": "assistant",
            "content": response_payload["response_text"],
            "timestamp": response_payload.get("timestamp", datetime.now().strftime("%H:%M:%S")),
            "engine_mode": response_payload.get("engine_mode", "LOCAL_ENGINE")
        })

        st.rerun()

