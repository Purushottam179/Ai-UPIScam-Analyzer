"""
Sidebar Navigation and System Status Component for Streamlit Dashboard.
Organized into commercial fintech domains: Overview, Detection, Intelligence, Investigation, and System.
"""

import os
from typing import Dict, List, Optional
import streamlit as st

from src.services.vernacular_service import VernacularWarningService
from src.ui.components import navigate_to_page

# Grouped page architecture as specified in commercial fintech layout
PAGE_GROUPS: Dict[str, List[str]] = {
    "Overview": [
        "🏠 Home Dashboard",
        "📊 Fraud Analytics",
        "🎯 Model Performance"
    ],
    "Detection": [
        "⚡ Transaction Risk Analyzer",
        "💳 UPI Payment Simulator",
        "💬 AI Scam Message Checker",
        "📷 UPI QR Code Scanner",
        "🎙️ Vishing Call Inspector",
        "🎭 Scam Scenario Simulator"
    ],
    "Intelligence": [
        "🕵️ Fraud Intelligence Center",
        "🕸️ Mule Ring Link Analysis",
        "📡 Live Fraud Monitoring",
        "🧠 Explainable AI Insights",
        "🤖 AI Fraud Assistant"
    ],
    "Investigation": [
        "📜 Transaction History",
        "📁 Fraud Investigation Center"
    ],
    "System": [
        "ℹ️ About Project"
    ]
}

# Complete flat roster for routing & backward compatibility with tests
PAGE_OPTIONS: List[str] = [page for group in PAGE_GROUPS.values() for page in group]


def render_sidebar() -> str:
    """
    Render clean cybersecurity-styled navigation sidebar organized by functional domain.

    Returns:
        str: Selected page name matching application routing keys.
    """
    with st.sidebar:
        # 1. Brand Card
        st.markdown(
            """
            <div class="sidebar-brand-card">
                <div class="sidebar-brand-logo">🛡️</div>
                <div class="sidebar-brand-title">UPI Fraud Shield</div>
                <div class="sidebar-brand-badge">Pre-Transaction Intelligence</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # 2. Prominent Quick-Action Detection Buttons
        st.markdown(
            '<div class="sidebar-section-title">⚡ QUICK DETECTION TOOLS</div>',
            unsafe_allow_html=True
        )
        col_q1, col_q2 = st.columns(2)
        with col_q1:
            if st.button("⚡ Risk Scan", key="quick_nav_risk_btn", use_container_width=True, help="Jump straight to Transaction Risk Analyzer"):
                navigate_to_page("⚡ Transaction Risk Analyzer")
        with col_q2:
            if st.button("💳 Simulator", key="quick_nav_sim_btn", use_container_width=True, help="Jump straight to UPI Payment Simulator"):
                navigate_to_page("💳 UPI Payment Simulator")

        # Handle programmatic navigation target if requested
        if "nav_target" in st.session_state:
            target = st.session_state.pop("nav_target")
            if target in PAGE_OPTIONS:
                st.session_state["current_page"] = target
                st.session_state["sidebar_domain_selector"] = "All Modules (Show All)"
                st.session_state["sidebar_page_radio"] = target

        # 3. Determine Active Page & Active Group from Session State
        current_page = st.session_state.get("current_page", PAGE_OPTIONS[0])
        if current_page not in PAGE_OPTIONS:
            current_page = PAGE_OPTIONS[0]
            st.session_state["current_page"] = current_page

        # Find which group the current page belongs to
        active_group = "Overview"
        for grp_name, pages in PAGE_GROUPS.items():
            if current_page in pages:
                active_group = grp_name
                break

        # If current page is not within current domain filter, auto-expand to "All Modules (Show All)"
        current_domain_sel = st.session_state.get("sidebar_domain_selector", "All Modules (Show All)")
        if current_domain_sel != "All Modules (Show All)" and current_page not in PAGE_GROUPS.get(current_domain_sel, []):
            current_domain_sel = "All Modules (Show All)"
            st.session_state["sidebar_domain_selector"] = current_domain_sel

        # 4. Domain Group Selector
        domain_list = ["All Modules (Show All)"] + list(PAGE_GROUPS.keys())
        default_domain_idx = domain_list.index(current_domain_sel) if current_domain_sel in domain_list else 0

        st.markdown(
            '<div class="sidebar-section-title">📂 NAVIGATION DOMAIN</div>',
            unsafe_allow_html=True
        )
        selected_domain = st.selectbox(
            "Navigation Domain",
            options=domain_list,
            index=default_domain_idx,
            label_visibility="collapsed",
            key="sidebar_domain_selector"
        )

        # Determine visible pages based on selected domain
        if selected_domain in ("All Modules (Show All)", "All Modules"):
            visible_pages = PAGE_OPTIONS
        else:
            visible_pages = PAGE_GROUPS.get(selected_domain, PAGE_OPTIONS)

        # Ensure radio selection key state is valid for visible options
        radio_val = st.session_state.get("sidebar_page_radio", current_page)
        if radio_val not in visible_pages:
            radio_val = visible_pages[0]
            st.session_state["sidebar_page_radio"] = radio_val

        page_index = visible_pages.index(radio_val)

        st.markdown(
            f'<div class="sidebar-section-title">📄 {selected_domain.upper()}</div>',
            unsafe_allow_html=True
        )
        selected_page = st.radio(
            "Select Module",
            options=visible_pages,
            index=page_index,
            label_visibility="collapsed",
            key="sidebar_page_radio"
        )

        # Synchronize active page in session state
        st.session_state["current_page"] = selected_page

        st.markdown("---")

        # 5. Engine Telemetry Status Widget with Gemini Status
        gemini_api_key = (
            os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or st.session_state.get("gemini_api_key")
        )
        gemini_status = "Connected 🟢" if gemini_api_key else "Offline (Local) ⚡"
        gemini_color = "#10b981" if gemini_api_key else "#06b6d4"

        st.markdown(
            f"""
            <div class="sidebar-telemetry-box">
                <div class="sidebar-telemetry-header">
                    <span>⚡ Engine Telemetry</span>
                    <span style="color: #10b981; font-weight: 800;">ONLINE</span>
                </div>
                <div class="sidebar-telemetry-row">
                    <span>Behavioral ML:</span>
                    <span style="color: #10b981; font-weight: 700;">GradientBoost</span>
                </div>
                <div class="sidebar-telemetry-row">
                    <span>Decision Cutoff:</span>
                    <span style="color: #06b6d4; font-weight: 700;">τ = 0.30</span>
                </div>
                <div class="sidebar-telemetry-row">
                    <span>NLP Scanner:</span>
                    <span style="color: #10b981; font-weight: 700;">Active (TF-IDF)</span>
                </div>
                <div class="sidebar-telemetry-row">
                    <span>XAI Explainer:</span>
                    <span style="color: #3b82f6; font-weight: 700;">TreeSHAP</span>
                </div>
                <div class="sidebar-telemetry-row">
                    <span>Gemini AI:</span>
                    <span style="color: {gemini_color}; font-weight: 700;">{gemini_status}</span>
                </div>
                <div class="sidebar-telemetry-row">
                    <span>Database:</span>
                    <span style="color: #06b6d4; font-weight: 700;">SQLite (cases.db)</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # 5. Live Session Counter & Quick Clear
        history_count = len(st.session_state.get("transaction_history", []))
        alerts_count = len(st.session_state.get("monitoring_alerts", []))
        st.markdown(
            f"""
            <div style="font-size: 0.76rem; color: #94a3b8; text-align: center; margin-bottom: 0.4rem;">
                Session: <strong>{history_count}</strong> txns | <strong>{alerts_count}</strong> alerts
            </div>
            """,
            unsafe_allow_html=True
        )

        if history_count > 0:
            if st.button("🗑️ Reset Session Logs", use_container_width=True):
                st.session_state["transaction_history"] = []
                st.session_state["monitoring_history"] = []
                st.session_state["monitoring_alerts"] = []
                st.rerun()

        # 6. Vernacular Language Selector
        st.markdown('<div class="sidebar-section-title">🌐 ADVISORY LANGUAGE</div>', unsafe_allow_html=True)
        lang_dict = VernacularWarningService.get_supported_languages()
        lang_keys = list(lang_dict.keys())
        active_lang = st.session_state.get("advisory_language", "en")
        active_idx = lang_keys.index(active_lang) if active_lang in lang_keys else 0
        selected_lang = st.selectbox(
            "Advisory Language",
            options=lang_keys,
            format_func=lambda k: lang_dict[k],
            index=active_idx,
            label_visibility="collapsed",
            key="sidebar_advisory_language"
        )
        st.session_state["advisory_language"] = selected_lang

        # 7. Version Footnote
        st.markdown(
            """
            <div style="margin-top: 0.75rem; padding-top: 0.5rem; border-top: 1px solid #1e293b; text-align: center; font-size: 0.68rem; color: #64748b;">
                Production v2.5 | Python 3.13 | Client Advisory Shield
            </div>
            """,
            unsafe_allow_html=True
        )

    return selected_page
