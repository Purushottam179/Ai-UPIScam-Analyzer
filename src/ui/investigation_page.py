"""
Fraud Investigation Center & Case Management Interface.

Provides a comprehensive SOC incident management console for investigating suspicious
UPI transactions, tracking triage workflows, recording findings, and generating
formal audit dossiers in PDF, CSV, and text formats.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.services.case_database import CaseDatabase
from src.services.case_manager import FraudCaseManager
from src.services.investigation_report import InvestigationReportGenerator
from src.services.cybercrime_dossier import CybercrimeDossierGenerator
from src.ui.components import (
    render_header,
    render_metric_card,
    apply_dark_theme_to_figure
)


@st.cache_resource
def get_case_manager() -> FraudCaseManager:
    """Initialize and cache the FraudCaseManager singleton."""
    return FraudCaseManager()


def _render_kpi_cards(counts: Dict[str, int]) -> None:
    """Render top operational KPI metric cards."""
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        render_metric_card(
            title="All Cases",
            value=f"{counts['total']}",
            subtitle="Total registered cases"
        )

    with col2:
        render_metric_card(
            title="Open Cases",
            value=f"{counts['open']}",
            delta="Awaiting Action" if counts['open'] > 0 else "None",
            delta_color="negative" if counts['open'] > 0 else "neutral",
            subtitle="Needs triage assignment"
        )

    with col3:
        render_metric_card(
            title="Under Investigation",
            value=f"{counts['under_investigation']}",
            delta="Active" if counts['under_investigation'] > 0 else "None",
            delta_color="neutral",
            subtitle="In progress"
        )

    with col4:
        render_metric_card(
            title="Resolved / Closed",
            value=f"{counts['resolved'] + counts['closed']}",
            delta="Completed",
            delta_color="positive",
            subtitle="Concluded inquiries"
        )

    with col5:
        render_metric_card(
            title="High Priority",
            value=f"{counts['high_priority']}",
            delta="Urgent" if counts['high_priority'] > 0 else "All Clear",
            delta_color="negative" if counts['high_priority'] > 0 else "positive",
            subtitle="Critical & High triage"
        )


def _render_case_roster_tab(manager: FraudCaseManager) -> None:
    """Render table of all cases with search and quick actions."""
    st.markdown("### 📋 Investigation Case Roster")

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        status_filter = st.selectbox(
            "Filter Status",
            options=["ALL", "Open", "Under Investigation", "Resolved", "Closed"],
            index=0,
            key="case_roster_status"
        )
    with c2:
        priority_filter = st.selectbox(
            "Filter Priority",
            options=["ALL", "Critical", "High", "Medium", "Low"],
            index=0,
            key="case_roster_priority"
        )
    with c3:
        search_query = st.text_input(
            "Search Cases",
            placeholder="Search Case ID, Txn ID, Payee, or VPA...",
            key="case_roster_search"
        )

    cases = manager.list_cases(
        status=status_filter,
        priority=priority_filter,
        search_query=search_query
    )

    st.markdown(
        f"<div style='font-size: 0.8rem; color: #9ca3af; margin-bottom: 0.5rem;'>Displaying <strong>{len(cases)}</strong> investigation cases:</div>",
        unsafe_allow_html=True
    )

    if not cases:
        st.info("ℹ️ No investigation cases match the selected criteria. Create a case from the '➕ Create Case' tab or reset filters.")
        return

    table_data = []
    for c in cases:
        table_data.append({
            "Case ID": c["case_id"],
            "Txn ID": c["transaction_id"],
            "Amount": f"₹{c['transaction_amount']:,.2f}",
            "Beneficiary": c["receiver_name"],
            "UPI ID": c["receiver_upi_id"],
            "Risk Tier": c["risk_category"],
            "Priority": c["priority"],
            "Status": c["status"],
            "Lead Analyst": c["assigned_investigator"],
            "Created": c["created_at"]
        })

    df = pd.DataFrame(table_data)
    st.dataframe(df, use_container_width=True, hide_index=True, height=350)


def _render_create_case_tab(manager: FraudCaseManager) -> None:
    """Render interactive wizard to create new investigation cases."""
    st.markdown("### ➕ Open Formal Fraud Investigation Case")
    st.caption("Initiate an investigation case from live monitoring streams, transaction history, or manual telemetry entry.")

    source_mode = st.radio(
        "Select Case Origin Source:",
        options=[
            "📡 From Live Monitoring Stream",
            "📜 From Transaction History",
            "✍️ Manual Transaction Telemetry Entry"
        ],
        horizontal=True
    )

    candidate_txn = None

    if "Live Monitoring" in source_mode:
        live_history = st.session_state.get("monitoring_history", [])
        if not live_history:
            st.warning("⚠️ No simulated transactions currently in the Live Monitoring stream. Navigate to '📡 Live Fraud Monitoring' and ingest transactions first, or select another source.")
        else:
            txn_labels = [
                f"{t['transaction_id']} | ₹{t['transaction_amount']:,.2f} | {t['receiver_name']} ({t['risk_category']})"
                for t in live_history
            ]
            sel_idx = st.selectbox("Select Monitored Transaction:", options=range(len(txn_labels)), format_func=lambda i: txn_labels[i])
            candidate_txn = live_history[sel_idx]

    elif "Transaction History" in source_mode:
        history = st.session_state.get("transaction_history", [])
        if not history:
            st.warning("⚠️ No transactions recorded in session history yet. Run a payment in '💳 UPI Payment Simulator' or select another source.")
        else:
            txn_labels = [
                f"{t.get('transaction_id', t.get('reference_id', 'TXN'))} | ₹{t.get('transaction_amount', t.get('amount', 0.0)):,.2f} | {t.get('receiver_name', 'Payee')} ({t.get('risk_category', 'TIER')})"
                for t in history
            ]
            sel_idx = st.selectbox("Select History Record:", options=range(len(txn_labels)), format_func=lambda i: txn_labels[i])
            candidate_txn = history[sel_idx]

    else:  # Manual entry
        st.markdown("##### Input Transaction Parameters:")
        m_col1, m_col2 = st.columns(2)
        with m_col1:
            m_txid = st.text_input("Transaction ID", value=f"SIM-TXN-{datetime.now().strftime('%H%M%S')}")
            m_amount = st.number_input("Amount (₹)", min_value=1.0, value=7500.0, step=100.0)
            m_rail = st.selectbox("Payment Channel", options=["P2P", "P2M", "COLLECT_REQUEST"], index=2)
            m_prob = st.slider("Model Fraud Probability", min_value=0.0, max_value=1.0, value=0.88, step=0.01)

        with m_col2:
            m_name = st.text_input("Beneficiary Name", value="Electricity Board Desk")
            m_vpa = st.text_input("Beneficiary UPI ID", value="elec.bill.support@paytm")
            m_cat = st.selectbox("Risk Category", options=["HIGH RISK", "SUSPICIOUS", "LOW RISK"], index=0)
            m_patterns = st.multiselect(
                "Triggered Behavioral Patterns",
                options=[
                    "High Velocity Burst (9 transfers in past 24h)",
                    "Transfer to Young/Unverified VPA (3 days old)",
                    "High-Value Transaction Anomaly (₹7,500 > ₹3,335.20)",
                    "Suspicious Collect Request Channel Solicitation",
                    "Geographic Location Mismatch Anomaly",
                    "Authentication Distress (2 prior failed attempts)"
                ],
                default=["Suspicious Collect Request Channel Solicitation", "Transfer to Young/Unverified VPA (3 days old)"]
            )

        candidate_txn = {
            "transaction_id": m_txid,
            "transaction_amount": m_amount,
            "transaction_type": m_rail,
            "fraud_probability": m_prob,
            "risk_category": m_cat,
            "risk_score": m_prob * 100.0,
            "receiver_name": m_name,
            "receiver_upi_id": m_vpa,
            "detected_patterns": m_patterns,
            "risk_explanations": ["High-risk inbound collect request solicitation from newly registered account."]
        }

    if candidate_txn:
        st.markdown("---")
        st.markdown("##### 📝 Configure Case Assignment & Initial Remarks")
        c_col1, c_col2 = st.columns(2)

        tx_id_str = str(candidate_txn.get("transaction_id", candidate_txn.get("reference_id", "")))
        cat_str = str(candidate_txn.get("risk_category", "LOW RISK")).upper()

        with c_col1:
            default_prio = "Critical" if "HIGH" in cat_str else ("High" if "SUSPICIOUS" in cat_str or "MEDIUM" in cat_str else "Medium")
            assigned_priority = st.selectbox(
                "Investigation Priority",
                options=["Critical", "High", "Medium", "Low"],
                index=["Critical", "High", "Medium", "Low"].index(default_prio)
            )
            assigned_analyst = st.text_input("Assigned Lead Investigator", value="Senior Fraud Analyst")

        with c_col2:
            initial_notes = st.text_area(
                "Initial Triage Remarks / Reason for Inquiry",
                value=f"Automated case initiation for transaction {tx_id_str}. Evaluated under risk tier {cat_str}."
            )

        if st.button("⚡ Open Formal Investigation Case", type="primary", use_container_width=True):
            try:
                new_case = manager.create_case(
                    transaction_data=candidate_txn,
                    priority=assigned_priority,
                    investigator=assigned_analyst,
                    initial_notes=initial_notes
                )
                st.success(f"✅ Case `{new_case['case_id']}` created successfully for Transaction `{tx_id_str}`!")
                st.session_state["selected_case_id"] = new_case["case_id"]
                st.rerun()
            except ValueError as ve:
                st.error(f"❌ {str(ve)}")
            except Exception as e:
                st.error(f"❌ Unexpected Error: {str(e)}")


def _render_case_dossier_tab(manager: FraudCaseManager) -> None:
    """Render comprehensive forensic case file with live updater and report downloads."""
    st.markdown("### 🔍 Forensic Case Dossier Workspace")

    all_cases = manager.list_cases()
    if not all_cases:
        st.info("ℹ️ No investigation cases registered in the system yet. Use the '➕ Create Case' tab to open an inquiry.")
        return

    case_ids = [c["case_id"] for c in all_cases]
    default_case = st.session_state.get("selected_case_id", case_ids[0])
    selected_idx = case_ids.index(default_case) if default_case in case_ids else 0

    selected_cid = st.selectbox(
        "Select Active Investigation Case:",
        options=case_ids,
        index=selected_idx,
        format_func=lambda cid: f"{cid} | Txn: {next((c['transaction_id'] for c in all_cases if c['case_id'] == cid), '')} | Status: {next((c['status'] for c in all_cases if c['case_id'] == cid), '')}"
    )
    st.session_state["selected_case_id"] = selected_cid

    case = manager.get_case(selected_cid)
    if not case:
        st.error("Case details could not be loaded.")
        return

    notes = manager.get_case_notes(selected_cid)
    timeline = manager.get_case_timeline(selected_cid)

    # Status Banner
    status_colors = {
        "Open": "#f59e0b",
        "Under Investigation": "#3b82f6",
        "Resolved": "#10b981",
        "Closed": "#6b7280"
    }
    prio_colors = {
        "Critical": "#ef4444",
        "High": "#f97316",
        "Medium": "#f59e0b",
        "Low": "#06b6d4"
    }

    scolor = status_colors.get(case["status"], "#9ca3af")
    pcolor = prio_colors.get(case["priority"], "#9ca3af")

    st.markdown(
        f"""
        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem; margin-bottom: 1rem;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="font-size: 1.4rem; font-weight: 800; color: #f9fafb;">{case['case_id']}</span>
                    <span style="color: #9ca3af; font-size: 0.9rem; margin-left: 0.75rem;">Linked Txn: <code>{case['transaction_id']}</code></span>
                </div>
                <div>
                    <span style="background-color: {pcolor}22; color: {pcolor}; border: 1px solid {pcolor}55; padding: 0.25rem 0.6rem; border-radius: 4px; font-weight: 700; font-size: 0.8rem; margin-right: 0.5rem;">
                        {case['priority'].upper()} PRIORITY
                    </span>
                    <span style="background-color: {scolor}22; color: {scolor}; border: 1px solid {scolor}55; padding: 0.25rem 0.6rem; border-radius: 4px; font-weight: 700; font-size: 0.8rem;">
                        {case['status'].upper()}
                    </span>
                </div>
            </div>
            <div style="font-size: 0.8rem; color: #9ca3af; margin-top: 0.5rem;">
                <strong>Lead Investigator:</strong> {case['assigned_investigator']} | <strong>Created:</strong> {case['created_at']} | <strong>Last Updated:</strong> {case['updated_at']}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Quick Triage Actions
    with st.expander("⚡ Quick Triage & Case Status Management", expanded=False):
        u_col1, u_col2, u_col3 = st.columns([1.5, 1.5, 2])
        with u_col1:
            new_st = st.selectbox(
                "Update Status",
                options=["Open", "Under Investigation", "Resolved", "Closed"],
                index=["Open", "Under Investigation", "Resolved", "Closed"].index(case["status"])
            )
            if new_st != case["status"]:
                if st.button("Confirm Status Change", key="btn_update_status"):
                    manager.update_case_status(case["case_id"], new_st, actor=case["assigned_investigator"])
                    st.rerun()

        with u_col2:
            new_pr = st.selectbox(
                "Update Priority",
                options=["Critical", "High", "Medium", "Low"],
                index=["Critical", "High", "Medium", "Low"].index(case["priority"])
            )
            if new_pr != case["priority"]:
                if st.button("Confirm Priority Change", key="btn_update_priority"):
                    manager.update_case_priority(case["case_id"], new_pr, actor=case["assigned_investigator"])
                    st.rerun()

        with u_col3:
            st.caption(f"Resolution Timestamp: {case.get('resolution_timestamp') or 'Pending Completion'}")

    # Forensic Details Grid
    st.markdown("#### 🔬 Forensic Telemetry & AI Model Intelligence")
    d_col1, d_col2 = st.columns(2)

    with d_col1:
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem; height: 100%;">
                <div style="font-size: 0.85rem; font-weight: 700; color: #06b6d4; margin-bottom: 0.5rem;">
                    💳 Transaction Telemetry
                </div>
                <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Transfer Amount:</strong> ₹{case['transaction_amount']:,.2f}</p>
                <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Beneficiary Name:</strong> {case['receiver_name']}</p>
                <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Beneficiary VPA:</strong> <code>{case['receiver_upi_id']}</code></p>
                <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Payment Rail:</strong> {case['transaction_type']}</p>
                <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Model Fraud Probability:</strong> <span style="color: #ef4444; font-weight: 700;">{case['fraud_probability']:.2%}</span> (Cutoff τ = 0.30)</p>
                <p style="font-size: 0.85rem; margin: 0.2rem 0;"><strong>Risk Category:</strong> <strong>{case['risk_category']}</strong> (Score: {case['risk_score']:.1f}/100)</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with d_col2:
        st.markdown(
            """
            <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem; height: 100%;">
                <div style="font-size: 0.85rem; font-weight: 700; color: #f59e0b; margin-bottom: 0.5rem;">
                    ⚠️ Active Behavioral Threat Patterns
                </div>
            """,
            unsafe_allow_html=True
        )
        if case["detected_patterns"]:
            for pat in case["detected_patterns"]:
                st.markdown(f"- 🔴 `{pat}`")
        else:
            st.markdown("<p style='font-size: 0.8rem; color: #10b981;'>✅ No abnormal behavioral anomaly patterns detected.</p>", unsafe_allow_html=True)

        if case["model_explanation"]:
            st.markdown("<div style='font-size: 0.8rem; font-weight: 700; color: #9ca3af; margin-top: 0.5rem;'>Model Attributions:</div>", unsafe_allow_html=True)
            for exp in case["model_explanation"]:
                st.markdown(f"<span style='font-size: 0.75rem; color: #fca5a5;'>• {exp}</span>", unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)

    # Defensive Recommendations
    st.markdown("---")
    st.markdown("#### 🛡️ AI Defensive Investigation Protocols")
    for r in case["recommendations"]:
        st.markdown(f"- 🧭 **Guidance:** {r}")

    # Case Findings Editor
    st.markdown("---")
    st.markdown("#### 📝 Case Findings & Conclusion")
    curr_findings = st.text_area("Formal Findings Summary", value=case.get("findings", ""), key="input_findings")
    if st.button("Save Findings", key="btn_save_findings"):
        manager.update_case_findings(case["case_id"], curr_findings, actor=case["assigned_investigator"])
        st.success("Findings saved.")
        st.rerun()

    # Notes & Timeline
    st.markdown("---")
    n_col1, n_col2 = st.columns(2)

    with n_col1:
        st.markdown(f"##### 💬 Investigator Notes ({len(notes)})")
        new_note = st.text_area("Add Investigation Remark", placeholder="Enter forensic observation or customer interview note...", key="input_new_note")
        if st.button("Log Note", key="btn_log_note"):
            if new_note.strip():
                manager.add_case_note(case["case_id"], new_note, author=case["assigned_investigator"])
                st.success("Note logged.")
                st.rerun()
            else:
                st.warning("Note cannot be empty.")

        if notes:
            for n in reversed(notes):
                st.markdown(
                    f"""
                    <div style="background-color: #1f2937; border-radius: 6px; padding: 0.6rem 0.8rem; margin-top: 0.5rem;">
                        <div style="font-size: 0.75rem; color: #9ca3af; display: flex; justify-content: space-between;">
                            <span><strong>{n['author']}</strong></span>
                            <span>{n['timestamp']}</span>
                        </div>
                        <div style="font-size: 0.85rem; color: #e5e7eb; margin-top: 0.25rem;">
                            {n['note_text']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        else:
            st.caption("No notes recorded yet.")

    with n_col2:
        st.markdown(f"##### ⏱️ Case Audit Timeline ({len(timeline)})")
        if timeline:
            for t in reversed(timeline):
                st.markdown(
                    f"""
                    <div style="border-left: 2px solid #06b6d4; padding-left: 0.75rem; margin-bottom: 0.6rem;">
                        <div style="font-size: 0.75rem; color: #06b6d4; font-weight: 700;">
                            {t['action_type']} | {t['timestamp']}
                        </div>
                        <div style="font-size: 0.8rem; color: #e5e7eb;">
                            {t['description']}
                        </div>
                        <div style="font-size: 0.7rem; color: #6b7280;">Actor: {t['actor']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        else:
            st.caption("No timeline events.")

    # Export Dossier
    st.markdown("---")
    st.markdown("#### 📥 Export Incident Investigation Report & Law Enforcement Dossier")
    st.caption("Generate verifiable compliance packages and formal Indian Cyber Crime (1930) reporting dossiers.")

    exp_col1, exp_col2, exp_col3 = st.columns(3)

    # 1. PDF Export
    with exp_col1:
        pdf_bytes = InvestigationReportGenerator.generate_pdf_report(case, notes, timeline)
        st.download_button(
            label="📄 Download PDF Dossier",
            data=pdf_bytes,
            file_name=f"{case['case_id']}_incident_report.pdf",
            mime="application/pdf",
            use_container_width=True
        )

    # 2. CSV Export
    with exp_col2:
        csv_str = InvestigationReportGenerator.generate_csv_report(case, notes, timeline)
        st.download_button(
            label="📊 Download CSV Audit Log",
            data=csv_str,
            file_name=f"{case['case_id']}_case_audit.csv",
            mime="text/csv",
            use_container_width=True
        )

    # 3. Plain Text Export
    with exp_col3:
        txt_str = InvestigationReportGenerator.generate_text_report(case, notes, timeline)
        st.download_button(
            label="📝 Download Text Summary",
            data=txt_str,
            file_name=f"{case['case_id']}_summary.txt",
            mime="text/plain",
            use_container_width=True
        )

    # 4. National Cyber Crime Reporting Portal (1930) FIR Generator
    st.markdown("---")
    with st.expander("⚖️ Generate National Cyber Crime (1930 / FIR) Legal Evidence Dossier", expanded=False):
        st.caption("Generate an automated formal complaint draft formatted for Indian Cyber Crime Police and the 1930 Helpline:")
        fir_dossier = CybercrimeDossierGenerator.generate_dossier(case)
        st.text_area(
            "Formal Cybercrime Complaint Draft (Ready to Submit):",
            value=fir_dossier["complaint_markdown"],
            height=260,
            key=f"fir_text_{case['case_id']}"
        )
        st.download_button(
            label="⚖️ Download 1930 Cyber Police Complaint (.txt)",
            data=fir_dossier["complaint_markdown"],
            file_name=f"{case['case_id']}_1930_cybercrime_complaint.txt",
            mime="text/plain",
            use_container_width=True
        )


def _render_analytics_tab(manager: FraudCaseManager) -> None:
    """Render interactive Plotly charts summarizing case volume, status, priority, and SLA."""
    st.markdown("### 📊 Investigation Analytics & Threat SLA Metrics")

    cases = manager.list_cases()
    if not cases:
        st.info("ℹ️ No investigation cases registered. Analytics will render once cases are logged.")
        return

    df = pd.DataFrame(cases)

    # Row 1: Status & Priority
    c1, c2 = st.columns(2)

    with c1:
        st.markdown("##### 1. Cases by Status")
        status_counts = df["status"].value_counts().reset_index()
        status_counts.columns = ["status", "count"]
        color_map = {
            "Open": "#f59e0b",
            "Under Investigation": "#3b82f6",
            "Resolved": "#10b981",
            "Closed": "#6b7280"
        }
        fig1 = px.pie(
            status_counts,
            names="status",
            values="count",
            hole=0.45,
            color="status",
            color_discrete_map=color_map
        )
        fig1.update_layout(height=280, margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(apply_dark_theme_to_figure(fig1), use_container_width=True)

    with c2:
        st.markdown("##### 2. Cases by Investigation Priority")
        prio_counts = df["priority"].value_counts().reset_index()
        prio_counts.columns = ["priority", "count"]
        prio_color_map = {
            "Critical": "#ef4444",
            "High": "#f97316",
            "Medium": "#f59e0b",
            "Low": "#06b6d4"
        }
        fig2 = px.bar(
            prio_counts,
            x="priority",
            y="count",
            color="priority",
            color_discrete_map=prio_color_map
        )
        fig2.update_layout(height=280, margin=dict(l=20, r=20, t=30, b=20), showlegend=False)
        st.plotly_chart(apply_dark_theme_to_figure(fig2), use_container_width=True)

    # Row 2: Chronological Creation & Original Risk Category
    c3, c4 = st.columns(2)

    with c3:
        st.markdown("##### 3. Case Volume Created Over Time")
        df_chrono = df.iloc[::-1].copy().reset_index(drop=True)
        df_chrono["cumulative_cases"] = range(1, len(df_chrono) + 1)
        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(
            x=list(range(1, len(df_chrono) + 1)),
            y=df_chrono["cumulative_cases"],
            mode="lines+markers",
            line=dict(color="#06b6d4", width=2),
            marker=dict(size=6, color="#06b6d4")
        ))
        fig3.update_layout(
            xaxis_title="Case Sequence",
            yaxis_title="Total Cases",
            height=280,
            margin=dict(l=20, r=20, t=30, b=20)
        )
        st.plotly_chart(apply_dark_theme_to_figure(fig3), use_container_width=True)

    with c4:
        st.markdown("##### 4. Original Risk Category Distribution")
        cat_counts = df["risk_category"].value_counts().reset_index()
        cat_counts.columns = ["risk_category", "count"]
        risk_colors = {
            "HIGH RISK": "#ef4444",
            "SUSPICIOUS": "#f59e0b",
            "MEDIUM RISK": "#f59e0b",
            "LOW RISK": "#10b981",
            "SAFE": "#10b981"
        }
        fig4 = px.pie(
            cat_counts,
            names="risk_category",
            values="count",
            hole=0.45,
            color="risk_category",
            color_discrete_map=risk_colors
        )
        fig4.update_layout(height=280, margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(apply_dark_theme_to_figure(fig4), use_container_width=True)


def render_investigation_page() -> None:
    """Main rendering entry point for the Fraud Investigation Center."""
    render_header(
        title="Fraud Investigation Center",
        subtitle="Automated fraud case creation, forensic triage, investigator notes, and compliance audit reporting."
    )

    st.markdown(
        """
        <div style="background-color: #1e1b4b; border: 1px solid #4338ca; border-radius: 8px; padding: 0.75rem 1rem; margin-bottom: 1.25rem;">
            <div style="display: flex; align-items: center;">
                <span style="font-size: 1.2rem; margin-right: 0.6rem;">📁</span>
                <span style="font-size: 0.85rem; color: #c7d2fe; font-weight: 500;">
                    <strong>INVESTIGATION WORKFLOW:</strong> This console facilitates structured incident investigation for flagged UPI transactions. All cases and notes are persistently stored in SQLite. Recommendations represent defensive protocols and do not imply formal bank disputes.
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    manager = get_case_manager()
    counts = manager.get_case_counts()

    # Top KPI Bar
    _render_kpi_cards(counts)
    st.markdown("---")

    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        f"📋 All Cases ({counts['total']})",
        "➕ Create Case",
        "🔍 Case Dossier Workspace",
        "📊 Investigation Analytics"
    ])

    with tab1:
        _render_case_roster_tab(manager)

    with tab2:
        _render_create_case_tab(manager)

    with tab3:
        _render_case_dossier_tab(manager)

    with tab4:
        _render_analytics_tab(manager)

