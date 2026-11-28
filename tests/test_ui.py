"""
Unit and Integration Tests for Streamlit Dashboard UI Modules.
Verifies module imports, data loaders, helper functions, and the dashboard configuration.
"""

import pytest
import pandas as pd
import plotly.graph_objects as go

from src.ui.components import (
    apply_dark_theme_to_figure,
    render_header,
    render_metric_card,
    render_golden_rule_banner,
    render_disclaimer
)
from src.ui.dashboard import load_dataset_summary
from src.ui.analytics_page import load_raw_dataset
from src.ui.performance_page import load_performance_metadata
from src.ui.history_page import load_demo_samples
from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer


def test_ui_components_figure_theming():
    """Verify Plotly figure dark theming helper applies expected styles."""
    fig = go.Figure(go.Bar(x=["A", "B"], y=[1, 2]))
    themed_fig = apply_dark_theme_to_figure(fig)

    assert themed_fig.layout.paper_bgcolor == "#111827"
    assert themed_fig.layout.plot_bgcolor == "#111827"
    assert themed_fig.layout.font.color == "#f3f4f6"


def test_dashboard_dataset_summary_loader():
    """Verify summary stats loader returns accurate real dataset figures."""
    summary = load_dataset_summary()

    assert "total" in summary
    assert "fraud" in summary
    assert "legit" in summary
    assert "fraud_rate" in summary
    assert summary["total"] >= 20000
    assert 5.0 <= summary["fraud_rate"] <= 10.0


def test_analytics_dataset_loader():
    """Verify raw dataset is loaded properly for the analytics page."""
    df = load_raw_dataset()

    assert not df.empty
    assert "transaction_amount" in df.columns
    assert "is_fraud" in df.columns
    assert "transaction_type" in df.columns
    assert len(df) >= 20000


def test_performance_metadata_loader():
    """Verify model performance metadata is successfully loaded."""
    meta = load_performance_metadata()

    assert "selected_champion_model" in meta
    assert meta["selected_champion_model"] == "Gradient Boosting"
    assert "optimal_threshold" in meta
    assert meta["optimal_threshold"] == 0.30
    assert "optimal_evaluation_metrics" in meta
    assert meta["optimal_evaluation_metrics"]["accuracy"] > 0.95


def test_demo_samples_loader():
    """Verify demo samples loader populates realistic transaction logs."""
    samples = load_demo_samples()

    assert isinstance(samples, list)
    assert len(samples) > 0
    first = samples[0]
    assert "reference_id" in first
    assert "amount" in first
    assert "fraud_probability" in first
    assert "risk_category" in first


def test_fraud_detector_service_instantiation():
    """Verify backend UPIFraudDetector is ready for UI consumption."""
    detector = UPIFraudDetector()
    assert detector.model is not None
    assert detector.feature_engineer is not None
    assert detector.classification_threshold == 0.30


def test_message_analyzer_service_instantiation():
    """Verify backend MessageAnalyzer is ready for UI consumption."""
    analyzer = MessageAnalyzer()
    assert analyzer.model_loaded is True
    res = analyzer.analyze_message("Payment for dinner")
    assert res["risk_tier"] == "SAFE"


def test_monitoring_page_and_sidebar_registration():
    """Verify Live Fraud Monitoring is registered in sidebar and render function is importable."""
    from src.ui.sidebar import PAGE_OPTIONS
    from src.ui.monitoring_page import render_monitoring_page

    assert "📡 Live Fraud Monitoring" in PAGE_OPTIONS
    assert callable(render_monitoring_page)


def test_investigation_page_and_sidebar_registration():
    """Verify Fraud Investigation Center is registered in sidebar and render function is importable."""
    from src.ui.sidebar import PAGE_OPTIONS
    from src.ui.investigation_page import render_investigation_page

    assert "📁 Fraud Investigation Center" in PAGE_OPTIONS
    assert callable(render_investigation_page)


def test_assistant_page_and_sidebar_registration():
    """Verify AI Fraud Assistant is registered in sidebar and render function is importable."""
    from src.ui.sidebar import PAGE_OPTIONS
    from src.ui.assistant_page import render_assistant_page

    assert "🤖 AI Fraud Assistant" in PAGE_OPTIONS
    assert callable(render_assistant_page)




