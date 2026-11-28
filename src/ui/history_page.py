"""
Transaction History Page for Streamlit Dashboard.
Maintains session logs of evaluated transactions, provides filtering, and allows CSV exports.
"""

from pathlib import Path
from datetime import datetime
import streamlit as st
import pandas as pd

from src.ui.components import render_header

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SAMPLE_CSV_PATH = BASE_DIR / "reports" / "sample_fraud_predictions.csv"


def load_demo_samples() -> list:
    """Load pre-recorded sample demonstrations from reports."""
    if not SAMPLE_CSV_PATH.exists():
        return []

    df = pd.read_csv(SAMPLE_CSV_PATH)
    samples = []
    for idx, row in df.iterrows():
        samples.append({
            "reference_id": f"UPI-SAMPLE-00{idx+1}",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "amount": f"₹{float(row['transaction_amount']):,.2f}",
            "transaction_type": str(row["transaction_type"]),
            "fraud_probability": f"{float(row['predicted_fraud_probability'])*100:.2f}%",
            "risk_category": str(row["risk_category"]),
            "risk_score": float(row["risk_score_100"]),
            "domain_override": "COLLECT_REQUEST" in str(row["transaction_type"]),
            "recommendation": str(row["recommended_action"])
        })
    return samples


def render_history_page() -> None:
    """Render the Transaction History evaluation log page."""
    render_header(
        title="Transaction History & Audit Log",
        subtitle="Review, filter, and export simulated pre-payment fraud risk assessments",
        icon="📜"
    )

    if "transaction_history" not in st.session_state:
        st.session_state["transaction_history"] = []

    history = st.session_state["transaction_history"]

    # Action bar
    action_col1, action_col2 = st.columns([3, 1])
    with action_col2:
        if st.button("📥 Load Sample Demonstrations", use_container_width=True):
            samples = load_demo_samples()
            if samples:
                st.session_state["transaction_history"].extend(samples)
                st.success(f"Loaded {len(samples)} realistic scenarios into history!")
                st.rerun()

    # Empty State check
    if not history:
        st.markdown(
            """
            <div style="background-color: #111827; border: 1px dashed #374151; border-radius: 12px; padding: 3rem; text-align: center; margin: 2rem 0;">
                <div style="font-size: 2.5rem; margin-bottom: 0.75rem;">📁</div>
                <h3 style="color: #f3f4f6; margin-bottom: 0.5rem;">No Transactions Evaluated in Current Session</h3>
                <p style="color: #9ca3af; max-width: 500px; margin: 0 auto 1.5rem auto; font-size: 0.9rem;">
                    You have not simulated any pending payments yet. Evaluate transactions on the 
                    <strong>Transaction Risk Analyzer</strong> page or click <strong>Load Sample Demonstrations</strong> above.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        col_a, col_b, col_c = st.columns([1, 2, 1])
        with col_b:
            if st.button("⚡ Open Transaction Risk Analyzer", use_container_width=True):
                st.session_state["current_page"] = "⚡ Transaction Risk Analyzer"
                st.rerun()
        return

    # Convert to DataFrame
    df_history = pd.DataFrame(history)

    # Filter row
    filter_col1, filter_col2, filter_col3 = st.columns([2, 2, 1])

    with filter_col1:
        risk_filter = st.selectbox(
            "Filter by Risk Category:",
            options=["ALL CATEGORIES", "HIGH RISK", "MEDIUM RISK", "LOW RISK"],
            index=0
        )

    with filter_col2:
        search_query = st.text_input(
            "Search Reference ID or Rail:",
            placeholder="e.g. UPI-2026 or COLLECT"
        )

    with filter_col3:
        st.markdown("<div style='height: 1.85rem;'></div>", unsafe_allow_html=True)
        if st.button("🗑️ Clear Log", use_container_width=True):
            st.session_state["transaction_history"] = []
            st.rerun()

    # Apply filters
    filtered_df = df_history.copy()

    if risk_filter != "ALL CATEGORIES":
        filtered_df = filtered_df[filtered_df["risk_category"].str.upper() == risk_filter]

    if search_query.strip():
        q = search_query.lower()
        filtered_df = filtered_df[
            filtered_df["reference_id"].str.lower().str.contains(q) |
            filtered_df["transaction_type"].str.lower().str.contains(q)
        ]

    # Metrics summary
    st.markdown(f"#### 📋 Evaluated Records ({len(filtered_df)} of {len(df_history)})")

    # Display table
    cols_to_show = [
        "reference_id",
        "timestamp",
        "receiver_name",
        "amount",
        "transaction_type",
        "fraud_probability",
        "risk_category",
        "risk_score",
        "user_decision"
    ]
    available_cols = [c for c in cols_to_show if c in filtered_df.columns]

    st.dataframe(
        filtered_df[available_cols].iloc[::-1],
        use_container_width=True,
        hide_index=True
    )

    # Export Button
    csv_bytes = filtered_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Filtered Log as CSV",
        data=csv_bytes,
        file_name=f"upi_fraud_evaluation_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
        use_container_width=True
    )

    st.caption("🔒 Privacy Guarantee: This log contains only simulated mathematical features and risk scores. Zero banking credentials or private user PINs are stored.")

