"""
Reusable UI Components and Theming Helpers for Streamlit.
Provides standardized, accessible, commercial fintech widgets.
"""

from typing import List, Dict, Any, Optional
import streamlit as st
import plotly.graph_objects as go


def navigate_to_page(page_name: str) -> None:
    """
    Safely navigate to any page across all domains.
    Sets the navigation target and triggers an immediate rerun so the sidebar
    can update its widgets before they are instantiated.
    """
    st.session_state["nav_target"] = page_name
    st.session_state["current_page"] = page_name
    st.rerun()


def apply_dark_theme_to_figure(fig: go.Figure) -> go.Figure:
    """
    Format a Plotly figure with the application's cybersecurity dark theme.
    """
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#111827",
        plot_bgcolor="#111827",
        font=dict(color="#f3f4f6", family="-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", size=11),
        margin=dict(l=40, r=40, t=50, b=40),
        legend=dict(
            bgcolor="rgba(17, 24, 39, 0.85)",
            bordercolor="#374151",
            borderwidth=1,
            font=dict(color="#e5e7eb")
        ),
        xaxis=dict(
            gridcolor="#1f2937",
            zerolinecolor="#374151",
            tickfont=dict(color="#9ca3af")
        ),
        yaxis=dict(
            gridcolor="#1f2937",
            zerolinecolor="#374151",
            tickfont=dict(color="#9ca3af")
        )
    )
    return fig


def render_header(
    title: str,
    subtitle: str,
    icon: str = "🛡️",
    badge_text: Optional[str] = None
) -> None:
    """
    Render a clean cybersecurity-themed page header banner.
    """
    badge_html = f'<span class="sidebar-brand-badge" style="margin-left: 0.75rem; vertical-align: middle;">{badge_text}</span>' if badge_text else ""
    st.markdown(
        f"""
        <div class="cyber-header">
            <h1 class="cyber-title">{icon} {title} {badge_html}</h1>
            <p class="cyber-subtitle">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_metric_card(
    label: Optional[str] = None,
    value: str = "0",
    delta: Optional[str] = None,
    delta_color: str = "#06b6d4",
    title: Optional[str] = None,
    subtitle: Optional[str] = None,
    icon: Optional[str] = None
) -> None:
    """
    Render a styled stat metric container.
    Supports both legacy (label, delta) and enterprise (title, subtitle, icon) interfaces.
    """
    card_title = title or label or "Metric"
    card_sub = subtitle or ""
    icon_html = f'<span style="font-size: 1.1rem; margin-right: 0.35rem;">{icon}</span>' if icon else ""

    # Normalize delta color keywords
    color_map = {
        "positive": "#10b981",
        "negative": "#ef4444",
        "neutral": "#06b6d4",
        "warning": "#f59e0b"
    }
    resolved_color = color_map.get(delta_color.lower(), delta_color)

    delta_html = f'<div class="stat-delta" style="color: {resolved_color};">▲ {delta}</div>' if delta else ""
    sub_html = f'<div class="stat-subtitle">{card_sub}</div>' if card_sub else ""

    st.markdown(
        f"""
        <div class="stat-card">
            <div>
                <div class="stat-label">{icon_html}{card_title}</div>
                <div class="stat-value">{value}</div>
            </div>
            <div>
                {delta_html}
                {sub_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_risk_badge(
    risk_category: str,
    score: Optional[float] = None,
    show_icon: bool = True
) -> str:
    """
    Return HTML for an accessible, styled risk badge.
    """
    cat_upper = str(risk_category).upper()
    score_text = f" ({score:.1f})" if score is not None else ""

    if "HIGH" in cat_upper:
        icon = "⛔ " if show_icon else ""
        return f'<span class="badge-high-risk">{icon}HIGH RISK{score_text}</span>'
    elif "MEDIUM" in cat_upper or "SUSPICIOUS" in cat_upper:
        icon = "⚠️ " if show_icon else ""
        return f'<span class="badge-suspicious">{icon}SUSPICIOUS{score_text}</span>'
    else:
        icon = "✅ " if show_icon else ""
        return f'<span class="badge-safe">{icon}ROUTINE SAFE{score_text}</span>'


def render_risk_banner(
    risk_category: str,
    risk_score: float,
    fraud_prob: float,
    alert_header: str,
    domain_override: bool = False
) -> None:
    """
    Render high-visibility tri-tier fraud risk assessment cards.
    """
    cat_upper = str(risk_category).upper()

    if "HIGH" in cat_upper:
        box_class = "advisory-danger"
        badge_html = render_risk_badge("HIGH RISK")
        color_hex = "#ef4444"
        icon = "🚨"
    elif "MEDIUM" in cat_upper or "SUSPICIOUS" in cat_upper:
        box_class = "advisory-warning"
        badge_html = render_risk_badge("SUSPICIOUS")
        color_hex = "#f59e0b"
        icon = "⚠️"
    else:
        box_class = "advisory-safe"
        badge_html = render_risk_badge("SAFE")
        color_hex = "#10b981"
        icon = "🛡️"

    override_html = (
        '<div style="margin-top: 0.65rem; color: #f87171; font-weight: 700; font-size: 0.85rem; display: flex; align-items: center; gap: 0.35rem;">'
        '⚡ Deterministic Safety Override Triggered (Critical Threat Vector)</div>'
        if domain_override else ""
    )

    st.markdown(
        f"""
        <div class="advisory-box {box_class}">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.75rem; flex-wrap: wrap; gap: 0.5rem;">
                <h3 style="margin: 0; color: #f8fafc; font-size: 1.25rem; font-weight: 800;">{icon} {alert_header}</h3>
                {badge_html}
            </div>
            <div style="display: flex; gap: 2.5rem; align-items: baseline; margin-top: 0.5rem; flex-wrap: wrap;">
                <div>
                    <span style="font-size: 0.78rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">Composite Risk Score:</span>
                    <span style="font-size: 1.55rem; font-weight: 800; color: {color_hex}; margin-left: 0.4rem;">{risk_score:.1f} / 100</span>
                </div>
                <div>
                    <span style="font-size: 0.78rem; color: #94a3b8; text-transform: uppercase; font-weight: 700; letter-spacing: 0.05em;">Model Fraud Probability:</span>
                    <span style="font-size: 1.55rem; font-weight: 800; color: {color_hex}; margin-left: 0.4rem;">{fraud_prob*100:.1f}%</span>
                </div>
            </div>
            {override_html}
        </div>
        """,
        unsafe_allow_html=True
    )


def render_recommended_action(risk_category: str, action_text: str) -> None:
    """
    Render recommended user action with cognitive caution guidance.
    """
    cat_upper = str(risk_category).upper()
    if "HIGH" in cat_upper:
        border_col = "#ef4444"
        bg_col = "rgba(239, 68, 68, 0.12)"
        title = "🛑 Mandatory Pre-Payment Protective Action"
    elif "MEDIUM" in cat_upper or "SUSPICIOUS" in cat_upper:
        border_col = "#f59e0b"
        bg_col = "rgba(245, 158, 11, 0.12)"
        title = "⚠️ Recommended 5-Second Cognitive Pause"
    else:
        border_col = "#10b981"
        bg_col = "rgba(16, 185, 129, 0.1)"
        title = "💡 Routine Pre-Payment Diligence"

    st.markdown(
        f"""
        <div style="border-left: 4px solid {border_col}; background: {bg_col}; border-radius: 8px; padding: 1rem 1.25rem; margin: 1rem 0;">
            <div style="font-weight: 800; color: #f8fafc; font-size: 0.95rem; margin-bottom: 0.35rem;">{title}</div>
            <div style="color: #e2e8f0; font-size: 0.9rem; line-height: 1.55;">{action_text}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_warning_panel(
    title: str,
    message: str,
    severity: str = "WARNING",
    details: Optional[List[str]] = None
) -> None:
    """
    Render an enterprise warning or alert panel with optional bullet points.
    """
    sev_upper = severity.upper()
    if "CRITICAL" in sev_upper or "DANGER" in sev_upper or "HIGH" in sev_upper:
        css_class = "advisory-danger"
        icon = "🚨"
        title_color = "#f87171"
    elif "INFO" in sev_upper:
        css_class = "advisory-safe"
        icon = "ℹ️"
        title_color = "#38bdf8"
    else:
        css_class = "advisory-warning"
        icon = "⚠️"
        title_color = "#fbbf24"

    details_html = ""
    if details:
        bullets = "".join([f"<li style='margin-bottom: 0.25rem;'>{d}</li>" for d in details])
        details_html = f"<ul style='margin: 0.5rem 0 0 1.2rem; color: #cbd5e1; font-size: 0.88rem;'>{bullets}</ul>"

    st.markdown(
        f"""
        <div class="advisory-box {css_class}">
            <div style="font-weight: 800; color: {title_color}; font-size: 1rem; margin-bottom: 0.35rem;">
                {icon} {title}
            </div>
            <div style="color: #f1f5f9; font-size: 0.9rem; line-height: 1.5;">
                {message}
            </div>
            {details_html}
        </div>
        """,
        unsafe_allow_html=True
    )


def render_info_card(
    title: str,
    content: str,
    icon: str = "ℹ️",
    border_color: str = "#0284c7"
) -> None:
    """
    Render a clean informational card.
    """
    st.markdown(
        f"""
        <div style="background-color: #131d33; border: 1px solid #1e293b; border-left: 4px solid {border_color}; border-radius: 8px; padding: 1rem 1.25rem; margin-bottom: 1rem;">
            <div style="font-weight: 700; color: #f8fafc; font-size: 0.95rem; margin-bottom: 0.25rem;">
                {icon} {title}
            </div>
            <div style="color: #cbd5e1; font-size: 0.88rem; line-height: 1.5;">
                {content}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_empty_state(
    title: str,
    description: str,
    icon: str = "📭"
) -> None:
    """
    Render a clean empty state card when records or feeds are empty.
    """
    st.markdown(
        f"""
        <div style="background-color: #131d33; border: 1px dashed #334155; border-radius: 12px; padding: 2.5rem 1.5rem; text-align: center; margin: 1.5rem 0;">
            <div style="font-size: 2.2rem; margin-bottom: 0.5rem;">{icon}</div>
            <div style="font-size: 1.1rem; font-weight: 700; color: #f8fafc; margin-bottom: 0.35rem;">{title}</div>
            <div style="font-size: 0.88rem; color: #94a3b8; max-width: 500px; margin: 0 auto; line-height: 1.5;">{description}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_error_card(
    title: str,
    message: str,
    error_details: Optional[str] = None
) -> None:
    """
    Render an accessible error card with expandable technical details.
    """
    st.markdown(
        f"""
        <div style="background-color: rgba(239, 68, 68, 0.12); border: 1px solid rgba(239, 68, 68, 0.4); border-radius: 8px; padding: 1rem 1.25rem; margin: 1rem 0;">
            <div style="font-weight: 800; color: #f87171; font-size: 0.95rem; margin-bottom: 0.25rem;">
                ❌ {title}
            </div>
            <div style="color: #fca5a5; font-size: 0.88rem; line-height: 1.5;">
                {message}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )
    if error_details:
        with st.expander("Technical Error Details"):
            st.code(error_details, language="text")


def render_confirmation_card(
    title: str,
    message: str,
    status: str = "SUCCESS"
) -> None:
    """
    Render a confirmation card for user actions.
    """
    is_success = "SUCCESS" in status.upper()
    color = "#10b981" if is_success else "#f59e0b"
    bg = "rgba(16, 185, 129, 0.12)" if is_success else "rgba(245, 158, 11, 0.12)"
    icon = "✅" if is_success else "ℹ️"

    st.markdown(
        f"""
        <div style="background: {bg}; border: 1px solid {color}55; border-radius: 8px; padding: 1rem 1.25rem; margin: 1rem 0;">
            <div style="font-weight: 800; color: #f8fafc; font-size: 0.95rem; margin-bottom: 0.25rem;">
                {icon} {title}
            </div>
            <div style="color: #e2e8f0; font-size: 0.88rem; line-height: 1.5;">
                {message}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_golden_rule_banner() -> None:
    """
    Render high-prominence golden rule of UPI.
    """
    st.markdown(
        """
        <div class="golden-rule-card">
            <h4 style="margin: 0 0 0.4rem 0; color: #f87171; font-size: 1rem; font-weight: 800; display: flex; align-items: center; gap: 0.4rem;">
                👑 Golden Rule of UPI Security
            </h4>
            <p style="margin: 0; color: #fecaca; font-size: 0.9rem; line-height: 1.5;">
                You <strong>NEVER</strong> need to enter your UPI PIN to <strong>RECEIVE</strong> money, cashbacks, or refunds.
                Entering your UPI PIN always <strong>DEDUCTS</strong> money from your bank account.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_disclaimer() -> None:
    """
    Render standard non-blocking ethical and legal disclaimer.
    """
    st.markdown(
        """
        <div class="footer-disclaimer">
            🛡️ <strong>AI-Powered UPI Fraud Detection Shield</strong> | Pre-Transaction Cognitive Security Architecture<br>
            <em>Advisory Screening Notice: This system operates as a client-side advisory tool to warn users before payment authentication.
            It does not block transactions at the NPCI/PSP switch level and never collects or handles actual UPI PINs, OTPs, or bank passwords.</em>
        </div>
        """,
        unsafe_allow_html=True
    )
