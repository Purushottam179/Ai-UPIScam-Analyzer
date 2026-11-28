"""
Money Mule Ring & Graph Link Analysis Streamlit Page.

Visualizes multi-hop payment networks, uncovers money-laundering hubs,
and pinpoints mule accounts using graph centrality algorithms.
"""

from typing import Dict, Any, List
import streamlit as st
import pandas as pd

from src.services.mule_network import MuleNetworkAnalyzer
from src.ui.components import render_header, render_metric_card


def render_mule_network_page() -> None:
    """Render the Mule Ring & Graph Link Analysis page."""
    render_header(
        title="Money Mule Ring & Link Analysis",
        subtitle="Graph-theoretic topological detection of multi-hop mule account cascades, rapid layering hubs, and cash-out terminal nodes.",
        icon="🕸️"
    )

    analyzer = MuleNetworkAnalyzer()
    mule_list = analyzer.detect_mule_accounts()

    # 1. Metric Overview Cards
    col_m1, col_m2, col_m3, col_m4 = st.columns(4)

    total_nodes = analyzer.graph.number_of_nodes()
    total_edges = analyzer.graph.number_of_edges()
    flagged_mules = len(mule_list)
    total_mule_volume = sum(m["total_inflow"] for m in mule_list)

    with col_m1:
        render_metric_card(
            title="Monitored VPAs",
            value=f"{total_nodes:,}",
            delta="Active Nodes",
            delta_color="neutral",
            subtitle="Graph Vertices",
            icon="🌐"
        )
    with col_m2:
        render_metric_card(
            title="Payment Rails / Edges",
            value=f"{total_edges:,}",
            delta="Directed Flows",
            delta_color="neutral",
            subtitle="Graph Connections",
            icon="🔀"
        )
    with col_m3:
        render_metric_card(
            title="Identified Mules",
            value=f"{flagged_mules:,}",
            delta="High-Risk Hubs",
            delta_color="negative",
            subtitle="Cascading Nodes",
            icon="🚨"
        )
    with col_m4:
        render_metric_card(
            title="Mule Flow Volume",
            value=f"₹{total_mule_volume:,.2f}",
            delta="Flagged Capital",
            delta_color="warning",
            subtitle="Siphoned Pipeline",
            icon="💰"
        )

    st.markdown("---")

    # 2. Interactive Network Graph
    st.markdown("### 🕸️ Interactive Payment Topology Visualizer")
    st.caption("Hover over any node to inspect in-degree, out-degree, flow volumes, and role classifications:")

    fig = analyzer.generate_network_figure()
    st.plotly_chart(fig, use_container_width=True)

    # 3. Identified Mule Account Dossier Table
    st.markdown("### 📋 Identified Mule Accounts & Risk Attribution")
    if mule_list:
        df_mule = pd.DataFrame(mule_list)
        df_mule["total_inflow"] = df_mule["total_inflow"].apply(lambda x: f"₹{x:,.2f}")
        df_mule["total_outflow"] = df_mule["total_outflow"].apply(lambda x: f"₹{x:,.2f}")
        df_mule["risk_score"] = df_mule["risk_score"].apply(lambda x: f"{x:.1f}%")

        display_df = df_mule.rename(columns={
            "vpa": "VPA Account Handle",
            "role": "Mule Ring Topology Role",
            "risk_score": "Laundering Probability",
            "in_degree": "Inbound Senders",
            "out_degree": "Outbound Transfers",
            "total_inflow": "Total Inflow (₹)",
            "total_outflow": "Total Outflow (₹)"
        })

        st.dataframe(display_df, use_container_width=True, hide_index=True)
    else:
        st.info("No active mule cascades detected in current graph snapshot.")
