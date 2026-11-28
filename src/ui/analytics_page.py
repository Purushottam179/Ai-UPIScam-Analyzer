"""
Fraud Analytics Page for Streamlit Dashboard.
Interactive exploratory data analysis and threat pattern intelligence using Plotly.
"""

from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from src.ui.components import render_header, apply_dark_theme_to_figure

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"


@st.cache_data
def load_raw_dataset() -> pd.DataFrame:
    """Load actual raw UPI transactions dataset for analytics."""
    if not RAW_DATA_PATH.exists():
        # Fallback dummy dataframe to prevent crashes if file is missing
        return pd.DataFrame()
    return pd.read_csv(RAW_DATA_PATH)


def render_analytics_page() -> None:
    """Render the Fraud Analytics page."""
    render_header(
        title="Fraud Analytics & Threat Intelligence",
        subtitle="Explore empirical fraud distributions, behavioral anomalies, and transaction patterns from real data",
        icon="📊"
    )

    df = load_raw_dataset()

    if df.empty:
        st.error("❌ Dataset not found at `data/raw/upi_transactions.csv`. Please verify the data directory.")
        return

    total_records = len(df)
    fraud_count = int(df["is_fraud"].sum())
    legit_count = total_records - fraud_count
    fraud_pct = (fraud_count / total_records) * 100

    # Top summary row
    st.markdown(
        f"""
        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1rem 1.5rem; margin-bottom: 1.5rem; display: flex; justify-content: space-around;">
            <div>
                <span style="color: #9ca3af; font-size: 0.8rem; text-transform: uppercase;">Total Telemetry Volume:</span>
                <div style="color: #f9fafb; font-size: 1.4rem; font-weight: 800;">{total_records:,}</div>
            </div>
            <div>
                <span style="color: #9ca3af; font-size: 0.8rem; text-transform: uppercase;">Fraudulent Transits:</span>
                <div style="color: #ef4444; font-size: 1.4rem; font-weight: 800;">{fraud_count:,} ({fraud_pct:.2f}%)</div>
            </div>
            <div>
                <span style="color: #9ca3af; font-size: 0.8rem; text-transform: uppercase;">Verified Legitimate:</span>
                <div style="color: #10b981; font-size: 1.4rem; font-weight: 800;">{legit_count:,} ({100-fraud_pct:.2f}%)</div>
            </div>
            <div>
                <span style="color: #9ca3af; font-size: 0.8rem; text-transform: uppercase;">Imbalance Ratio:</span>
                <div style="color: #06b6d4; font-size: 1.4rem; font-weight: 800;">1 : {int(legit_count/fraud_count)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    tabs = st.tabs([
        "💰 Amount & Rail Analysis",
        "🕒 Temporal & Hourly Patterns",
        "👤 Beneficiary & Account Age",
        "🚨 Anomaly & Authentication Distress"
    ])

    # Tab 1: Amount & Rail
    with tabs[0]:
        col1, col2 = st.columns(2)

        with col1:
            # Boxplot of transaction amounts
            box_fig = px.box(
                df,
                x="is_fraud",
                y="transaction_amount",
                color="is_fraud",
                color_discrete_map={0: "#10b981", 1: "#ef4444"},
                labels={"is_fraud": "Transaction Label (0=Legit, 1=Fraud)", "transaction_amount": "Amount (₹)"},
                title="<b>Transaction Amount Distribution by Class</b>",
                log_y=True
            )
            apply_dark_theme_to_figure(box_fig)
            st.plotly_chart(box_fig, use_container_width=True)

        with col2:
            # Fraud rate by Transaction Type
            type_agg = df.groupby("transaction_type")["is_fraud"].agg(["count", "sum", "mean"]).reset_index()
            type_agg["mean_pct"] = type_agg["mean"] * 100

            type_fig = px.bar(
                type_agg,
                x="transaction_type",
                y="mean_pct",
                text="mean_pct",
                color="transaction_type",
                color_discrete_sequence=["#3b82f6", "#10b981", "#ef4444"],
                labels={"transaction_type": "UPI Channel Rail", "mean_pct": "Fraud Incidence (%)"},
                title="<b>Fraud Rate Across Payment Channels (%)</b>"
            )
            type_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
            apply_dark_theme_to_figure(type_fig)
            st.plotly_chart(type_fig, use_container_width=True)

        st.caption("Notice: Collect Requests exhibit a starkly elevated fraud rate (~27%) compared to standard P2P and P2M transfers.")

    # Tab 2: Temporal
    with tabs[1]:
        hour_agg = df.groupby("transaction_hour")["is_fraud"].agg(["count", "sum", "mean"]).reset_index()
        hour_agg["fraud_rate_pct"] = hour_agg["mean"] * 100

        hour_fig = px.line(
            hour_agg,
            x="transaction_hour",
            y="fraud_rate_pct",
            markers=True,
            title="<b>Fraud Occurrence Rate Across 24 Hours of the Day (%)</b>",
            labels={"transaction_hour": "Hour of Day (0 to 23)", "fraud_rate_pct": "Fraud Incidence (%)"},
            color_discrete_sequence=["#ef4444"]
        )
        hour_fig.add_vrect(
            x0=0, x1=5,
            fillcolor="#f59e0b", opacity=0.15,
            layer="below", line_width=0,
            annotation_text="Off-Peak Window (00:00 - 05:00)", annotation_position="top left"
        )
        apply_dark_theme_to_figure(hour_fig)
        st.plotly_chart(hour_fig, use_container_width=True)

        st.caption("Temporal Insight: Fraud rates sharply peak during early morning hours (01:00 - 04:00 AM), when users exhibit delayed cognitive responses.")

    # Tab 3: Beneficiary
    with tabs[2]:
        col1, col2 = st.columns(2)

        with col1:
            # New Receiver Fraud Rate
            new_agg = df.groupby("is_new_receiver")["is_fraud"].agg(["count", "mean"]).reset_index()
            new_agg["fraud_pct"] = new_agg["mean"] * 100
            new_agg["Status"] = new_agg["is_new_receiver"].map({0: "Established Contact", 1: "First-Time Beneficiary"})

            new_fig = px.bar(
                new_agg,
                x="Status",
                y="fraud_pct",
                text="fraud_pct",
                color="Status",
                color_discrete_map={"Established Contact": "#10b981", "First-Time Beneficiary": "#ef4444"},
                title="<b>Fraud Incidence by Beneficiary Familiarity</b>",
                labels={"fraud_pct": "Fraud Rate (%)"}
            )
            new_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
            apply_dark_theme_to_figure(new_fig)
            st.plotly_chart(new_fig, use_container_width=True)

        with col2:
            # Receiver Age Distribution
            age_fig = px.histogram(
                df,
                x="receiver_age_days",
                color="is_fraud",
                barmode="overlay",
                color_discrete_map={0: "#10b981", 1: "#ef4444"},
                labels={"receiver_age_days": "Receiver Account Age (Days)", "is_fraud": "Is Fraud"},
                title="<b>Receiver VPA Maturity Distribution</b>",
                nbins=40
            )
            apply_dark_theme_to_figure(age_fig)
            st.plotly_chart(age_fig, use_container_width=True)

    # Tab 4: Anomaly Distress
    with tabs[3]:
        col1, col2 = st.columns(2)

        with col1:
            # Failed Attempts vs Fraud
            fail_agg = df.groupby("failed_attempts")["is_fraud"].agg(["count", "mean"]).reset_index()
            fail_agg["fraud_pct"] = fail_agg["mean"] * 100

            fail_fig = px.bar(
                fail_agg,
                x="failed_attempts",
                y="fraud_pct",
                text="fraud_pct",
                color_discrete_sequence=["#f59e0b"],
                title="<b>Fraud Rate by Prior Failed Auth Attempts</b>",
                labels={"failed_attempts": "Failed Attempts Count", "fraud_pct": "Fraud Rate (%)"}
            )
            fail_fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
            apply_dark_theme_to_figure(fail_fig)
            st.plotly_chart(fail_fig, use_container_width=True)

        with col2:
            # Device change and Location mismatch
            dev_loc = df.groupby(["device_change", "location_mismatch"])["is_fraud"].mean().reset_index()
            dev_loc["fraud_pct"] = dev_loc["is_fraud"] * 100
            dev_loc["Device Change"] = dev_loc["device_change"].map({0: "No", 1: "Yes"})
            dev_loc["Location Mismatch"] = dev_loc["location_mismatch"].map({0: "No", 1: "Yes"})

            dev_fig = px.bar(
                dev_loc,
                x="Device Change",
                y="fraud_pct",
                color="Location Mismatch",
                barmode="group",
                color_discrete_map={"No": "#3b82f6", "Yes": "#ef4444"},
                title="<b>Compound Anomaly: Device Change vs Geo Mismatch</b>",
                labels={"fraud_pct": "Fraud Rate (%)"}
            )
            dev_fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            apply_dark_theme_to_figure(dev_fig)
            st.plotly_chart(dev_fig, use_container_width=True)

