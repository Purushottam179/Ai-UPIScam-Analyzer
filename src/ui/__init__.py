"""
UI Package for AI-Powered UPI Fraud Detection Dashboard.
Provides modular components and page renderers for Streamlit.
"""

from src.ui.components import (
    render_header,
    render_metric_card,
    render_risk_banner,
    render_disclaimer,
    apply_dark_theme_to_figure
)
from src.ui.sidebar import render_sidebar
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

__all__ = [
    "render_header",
    "render_metric_card",
    "render_risk_banner",
    "render_disclaimer",
    "apply_dark_theme_to_figure",
    "render_sidebar",
    "render_dashboard_page",
    "render_simulator_page",
    "render_scenario_page",
    "render_transaction_page",
    "render_message_page",
    "render_explainability_page",
    "render_analytics_page",
    "render_intelligence_page",
    "render_monitoring_page",
    "render_investigation_page",
    "render_assistant_page",
    "render_history_page",
    "render_performance_page",
    "render_about_page"
]

