"""
Main Application Entry Point: AI-Powered UPI Fraud Detection Dashboard.

Integrates behavioral machine learning models, NLP scam detection, TreeSHAP
explainability, interactive Plotly visualizations, and session audit history into a
cohesive, production-grade cybersecurity interface.
"""

from pathlib import Path
import os
import streamlit as st

try:
    import dotenv
    # Load environment variables (e.g., GEMINI_API_KEY) from .env if present
    dotenv.load_dotenv()
except ImportError:
    pass

from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer
from src.ui.sidebar import render_sidebar, PAGE_OPTIONS
from src.ui.components import render_disclaimer
from src.ui.dashboard import render_dashboard_page
from src.ui.simulator_page import render_simulator_page
from src.ui.scenario_page import render_scenario_page
from src.ui.transaction_page import render_transaction_page
from src.ui.message_page import render_message_page
from src.ui.explainability_page import render_explainability_page
from src.ui.analytics_page import render_analytics_page
from src.ui.intelligence_page import render_intelligence_page
from src.ui.monitoring_page import render_monitoring_page
from src.ui.investigation_page import render_investigation_page
from src.ui.assistant_page import render_assistant_page
from src.ui.history_page import render_history_page
from src.ui.performance_page import render_performance_page
from src.ui.about_page import render_about_page
from src.ui.qr_page import render_qr_page
from src.ui.voice_page import render_voice_page
from src.ui.mule_network_page import render_mule_network_page

BASE_DIR = Path(__file__).resolve().parent
CSS_PATH = BASE_DIR / "assets" / "styles.css"


def inject_custom_styles() -> None:
    """Inject custom cybersecurity dark theme CSS."""
    if CSS_PATH.exists():
        with open(CSS_PATH, "r", encoding="utf-8") as f:
            css = f.read()
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading UPI Fraud Detection Model Engine...")
def load_fraud_detector() -> UPIFraudDetector:
    """Initialize and cache the UPIFraudDetector service."""
    return UPIFraudDetector()


@st.cache_resource(show_spinner="Loading NLP Scam Message Analyzer...")
def load_message_analyzer() -> MessageAnalyzer:
    """Initialize and cache the MessageAnalyzer service."""
    return MessageAnalyzer()


def _hydrate_cloud_secrets() -> None:
    """Copy Streamlit Cloud Secrets into os.environ when .env is absent."""
    for secret_key in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
        if not os.environ.get(secret_key):
            try:
                val = st.secrets.get(secret_key)
                if val:
                    os.environ[secret_key] = str(val)
            except Exception:
                pass


def main() -> None:
    """Main application orchestrator."""
    # 1. Configure Streamlit Page
    st.set_page_config(
        page_title="AI UPI Fraud Shield | Pre-Payment Defense",
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Hydrate Streamlit Community Cloud secrets if configured
    _hydrate_cloud_secrets()

    # 2. Inject Theming & Styles
    inject_custom_styles()

    # 3. Initialize Session State
    if "transaction_history" not in st.session_state:
        st.session_state["transaction_history"] = []

    # 4. Load Backend Services with Error Handling
    detector = None
    message_analyzer = None

    try:
        detector = load_fraud_detector()
    except Exception as e:
        st.error(f"⚠️ Behavioral Fraud Detection Engine Warning: {str(e)}")

    try:
        message_analyzer = load_message_analyzer()
    except Exception as e:
        st.error(f"⚠️ NLP Scam Message Analyzer Warning: {str(e)}")

    # 4.5 Synchronize Navigation Target before Sidebar Render
    if "nav_target" in st.session_state:
        target = st.session_state.pop("nav_target")
        if target in PAGE_OPTIONS:
            st.session_state["current_page"] = target
            st.session_state["sidebar_domain_selector"] = "All Modules (Show All)"
            st.session_state["sidebar_page_radio"] = target

    # 5. Render Navigation Sidebar
    selected_page = render_sidebar()

    # 6. Page Routing
    if selected_page == "🏠 Home Dashboard":
        render_dashboard_page(detector=detector)

    elif selected_page == "💳 UPI Payment Simulator":
        if detector and message_analyzer:
            render_simulator_page(detector, message_analyzer)
        else:
            st.error("❌ Required AI engines are offline. Please verify model artifacts in `artifacts/models/`.")

    elif selected_page == "🎭 Scam Scenario Simulator":
        if detector and message_analyzer:
            render_scenario_page(detector, message_analyzer)
        else:
            st.error("❌ Required AI engines are offline. Please verify model artifacts in `artifacts/models/`.")

    elif selected_page == "⚡ Transaction Risk Analyzer":
        if detector:
            render_transaction_page(detector)
        else:
            st.error("❌ Fraud Detection Engine is offline. Please verify artifacts in `artifacts/models/`.")

    elif selected_page in ("💬 AI Scam Message Checker", "AI Scam Message Checker"):
        if message_analyzer:
            render_message_page(message_analyzer)
        else:
            st.error("❌ Scam Message Analyzer is offline. Please verify `artifacts/models/message_model.joblib`.")

    elif selected_page in ("📷 UPI QR Code Scanner", "UPI QR Code Scanner"):
        render_qr_page()

    elif selected_page in ("🎙️ Vishing Call Inspector", "Vishing Call Inspector"):
        render_voice_page()

    elif selected_page in ("🕸️ Mule Ring Link Analysis", "Mule Ring Link Analysis"):
        render_mule_network_page()

    elif selected_page == "🧠 Explainable AI Insights":
        render_explainability_page()

    elif selected_page == "📊 Fraud Analytics":
        render_analytics_page()

    elif selected_page == "🕵️ Fraud Intelligence Center":
        if detector:
            render_intelligence_page(detector)
        else:
            st.error("❌ Fraud Detection Engine is offline. Please verify artifacts in `artifacts/models/`.")

    elif selected_page in ("📡 Live Fraud Monitoring", "Live Fraud Monitoring"):
        if detector:
            render_monitoring_page(detector)
        else:
            st.error("❌ Fraud Detection Engine is offline. Please verify artifacts in `artifacts/models/`.")

    elif selected_page in ("📁 Fraud Investigation Center", "Fraud Investigation Center"):
        render_investigation_page()

    elif selected_page in ("🤖 AI Fraud Assistant", "AI Fraud Assistant"):
        render_assistant_page()

    elif selected_page == "📜 Transaction History":
        render_history_page()

    elif selected_page == "🎯 Model Performance":
        render_performance_page()

    elif selected_page == "ℹ️ About Project":
        render_about_page()

    # 7. Render Global Disclaimer Footer
    render_disclaimer()


if __name__ == "__main__":
    main()
