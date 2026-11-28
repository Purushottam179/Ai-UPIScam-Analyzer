"""
Scam Scenario Simulator Page for Streamlit Dashboard.
Interactive sandbox evaluating 10 realistic UPI scam categories, cross-scenario
benchmarking, educational threat intelligence, and a 10-question challenge quiz.
"""

from typing import Dict, Any, List
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from src.services.scenarios import (
    SCENARIOS_CATALOG,
    QUIZ_QUESTIONS,
    get_all_scenarios,
    get_scenario_by_id,
    analyze_scenario,
    compare_all_scenarios,
    evaluate_quiz_answer
)
from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer
from src.ui.components import (
    render_header,
    render_risk_banner,
    render_recommended_action,
    render_golden_rule_banner,
    apply_dark_theme_to_figure
)


def render_scenario_page(
    detector: UPIFraudDetector,
    message_analyzer: MessageAnalyzer
) -> None:
    """Render the Scam Scenario Simulator page."""
    render_header(
        title="UPI Scam Scenario Simulator",
        subtitle="Empirical demonstration of how the AI shield detects and explains 10 prevalent cybercrime threat vectors",
        icon="🎭"
    )

    tabs = st.tabs([
        "🎭 Interactive Scenario Sandbox",
        "📊 Cross-Scenario Benchmark",
        "🎓 Learn to Identify UPI Scams",
        "🏆 Interactive Challenge Mode"
    ])

    # =========================================================================
    # TAB 1: INTERACTIVE SCENARIO SANDBOX
    # =========================================================================
    with tabs[0]:
        st.markdown("### 🎯 Select a Cybercrime Scam Scenario")
        st.write(
            "Select any of the 10 real-world fraud vectors below to simulate its payment telemetry "
            "and observe how the dual-signal behavioral and NLP models analyze the threat."
        )

        scenario_names = [f"{idx+1}. {s['name']} ({s['category']})" for idx, s in enumerate(SCENARIOS_CATALOG)]
        selected_idx = st.selectbox(
            "Choose a scenario to test:",
            options=range(len(SCENARIOS_CATALOG)),
            format_func=lambda i: scenario_names[i],
            index=0
        )

        sc = SCENARIOS_CATALOG[selected_idx]

        # Scenario Specification Card
        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.5rem; margin: 1rem 0;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                    <h3 style="margin: 0; color: #f9fafb;">{sc['name']}</h3>
                    <span class="cyber-tag" style="border-color: #06b6d4; color: #67e8f9;">{sc['category']}</span>
                </div>
                <p style="color: #cbd5e1; font-size: 0.95rem; line-height: 1.5; margin-bottom: 1rem;">
                    {sc['description']}
                </p>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; background-color: #0b0f19; padding: 1rem; border-radius: 8px;">
                    <div>
                        <span style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase;">Beneficiary Name:</span>
                        <div style="color: #f3f4f6; font-weight: 600;">{sc['receiver_name']}</div>
                    </div>
                    <div>
                        <span style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase;">Simulated UPI ID:</span>
                        <div style="color: #06b6d4; font-family: monospace;">{sc['receiver_upi_id']}</div>
                    </div>
                    <div>
                        <span style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase;">Payment Amount:</span>
                        <div style="color: #f9fafb; font-weight: 700; font-size: 1.1rem;">₹{sc['transaction_amount']:,.2f}</div>
                    </div>
                    <div>
                        <span style="font-size: 0.75rem; color: #9ca3af; text-transform: uppercase;">Payment Channel:</span>
                        <div><span class="cyber-tag">{sc['transaction_type']}</span></div>
                    </div>
                </div>
                <div style="margin-top: 1rem; padding: 0.85rem 1rem; background: rgba(239, 68, 68, 0.08); border-left: 3px solid #ef4444; border-radius: 0 8px 8px 0;">
                    <span style="font-size: 0.75rem; color: #f87171; text-transform: uppercase; font-weight: 700;">Simulated Lure / SMS Note:</span>
                    <div style="color: #fecaca; font-style: italic; font-size: 0.9rem; margin-top: 0.25rem;">
                        "{sc['message_text']}"
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button("🔍 ANALYZE SCENARIO THROUGH AI SHIELD", use_container_width=True):
            with st.spinner("Executing dual-signal behavioral inference, NLP threat classification, and SHAP attribution..."):
                res = analyze_scenario(sc, detector, message_analyzer)

            st.markdown("---")
            st.markdown("### 📋 Dual-Signal Model Evaluation Output")

            # Risk Banner
            render_risk_banner(
                risk_category=res["risk_category"],
                risk_score=res["risk_score"],
                fraud_prob=res["final_fraud_probability"],
                alert_header=f"Scenario Assessment: {res['risk_category']}",
                domain_override=res["domain_override"]
            )

            # Probabilities Row
            st.markdown("#### ⚖️ Dual-Signal Probabilities")
            p_col1, p_col2, p_col3 = st.columns(3)
            with p_col1:
                st.metric("Behavioral ML Risk", f"{res['transaction_risk_probability']*100:.1f}%")
                st.progress(min(1.0, max(0.0, res["transaction_risk_probability"])))
                st.caption("Gradient Boosting on Telemetry")
            with p_col2:
                st.metric("NLP Scam Message Risk", f"{res['message_scam_probability']*100:.1f}%")
                st.progress(min(1.0, max(0.0, res["message_scam_probability"])))
                st.caption("MultinomialNB on Phishing Text")
            with p_col3:
                st.metric("Composite Risk Score", f"{res['risk_score']:.1f} / 100")
                st.caption(f"Risk Tier: {res['risk_category']}")

            # Golden Rule if Collect Request
            if sc["transaction_type"] == "COLLECT_REQUEST" or res["domain_override"]:
                render_golden_rule_banner()

            # Active Warning Indicators
            st.markdown("#### 🚨 Identified Warning Factors")
            for idx, ind in enumerate(res["indicators"], 1):
                icon = "⛔" if "HIGH" in str(res["risk_category"]).upper() else "⚠️"
                st.markdown(f"- {icon} **Factor {idx}:** {ind}")

            # Explainable AI Local Attributions
            st.markdown("#### 🧠 Explainable AI Local Feature Breakdown")
            st.caption(f"Explainer Engine: {res['explainer_engine']}")

            all_factors = []
            for f in res.get("factors_increasing_risk", []):
                if isinstance(f, dict):
                    all_factors.append((f.get("readable_name", str(f)), f.get("contribution", 0.1), "#ef4444"))
                else:
                    all_factors.append((str(f)[:35], 0.1, "#ef4444"))
            for f in res.get("factors_decreasing_risk", []):
                if isinstance(f, dict):
                    all_factors.append((f.get("readable_name", str(f)), f.get("contribution", -0.1), "#10b981"))
                else:
                    all_factors.append((str(f)[:35], -0.1, "#10b981"))

            all_factors.sort(key=lambda x: abs(x[1]), reverse=True)
            top_factors = all_factors[:6]

            if top_factors:
                fig_shap = go.Figure(
                    go.Bar(
                        x=[f[1] for f in top_factors],
                        y=[f[0][:35] for f in top_factors],
                        orientation="h",
                        marker=dict(color=[f[2] for f in top_factors]),
                        text=[f"{f[1]:+.4f}" for f in top_factors],
                        textposition="auto"
                    )
                )
                fig_shap.update_layout(
                    title="<b>Top Feature Contributions to Fraud Probability</b>",
                    xaxis_title="SHAP Attribution Impact (Red = Increases Fraud Risk, Green = Reduces)",
                    height=280
                )
                apply_dark_theme_to_figure(fig_shap)
                st.plotly_chart(fig_shap, use_container_width=True)

            # Recommended Action
            render_recommended_action(res["risk_category"], res["recommended_action"])

    # =========================================================================
    # TAB 2: CROSS-SCENARIO BENCHMARK
    # =========================================================================
    with tabs[1]:
        st.markdown("### 📊 Cross-Scenario Comparative Benchmark")
        st.write(
            "This benchmark passes all 10 threat scenarios through the model pipeline to evaluate "
            "how behavioral telemetry and NLP phishing probabilities correlate across fraud categories."
        )

        with st.spinner("Computing comparative benchmark across all 10 threat scenarios..."):
            comparison_data = compare_all_scenarios(detector, message_analyzer)

        df_comp = pd.DataFrame(comparison_data)

        # Plotly Grouped Bar Chart
        fig_comp = go.Figure()
        fig_comp.add_trace(
            go.Bar(
                name="Behavioral ML Probability",
                x=[row["scenario_name"] for row in comparison_data],
                y=[row["transaction_risk_probability"] * 100 for row in comparison_data],
                marker_color="#3b82f6"
            )
        )
        fig_comp.add_trace(
            go.Bar(
                name="NLP Scam Probability",
                x=[row["scenario_name"] for row in comparison_data],
                y=[row["message_scam_probability"] * 100 for row in comparison_data],
                marker_color="#ef4444"
            )
        )

        fig_comp.update_layout(
            barmode="group",
            title="<b>Dual-Signal Risk Probability Comparison Across All 10 Scenarios (%)</b>",
            xaxis_title="Threat Scenario",
            yaxis_title="Probability (%)",
            height=400,
            xaxis_tickangle=-30
        )
        apply_dark_theme_to_figure(fig_comp)
        st.plotly_chart(fig_comp, use_container_width=True)

        # Benchmark Data Table
        st.markdown("#### 📋 Detailed Empirical Benchmark Table")
        table_rows = []
        for row in comparison_data:
            table_rows.append({
                "Scenario Name": row["scenario_name"],
                "Category": row["category"],
                "Amount": f"₹{row['transaction_amount']:,.2f}",
                "Behavioral Prob": f"{row['transaction_risk_probability']*100:.1f}%",
                "NLP Scam Prob": f"{row['message_scam_probability']*100:.1f}%",
                "Composite Risk": f"{row['risk_score']:.1f}",
                "Assessed Risk Tier": row["risk_category"],
                "Domain Override": "Yes" if row["domain_override"] else "No"
            })

        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    # =========================================================================
    # TAB 3: LEARN TO IDENTIFY UPI SCAMS (EDUCATIONAL ACADEMY)
    # =========================================================================
    with tabs[2]:
        st.markdown("### 🎓 Threat Intelligence Academy: Master UPI Cyber Defense")
        st.write(
            "Explore in-depth technical and psychological dissections of the 10 most common UPI scam vectors. "
            "Understand the exploitation mechanics, cognitive biases targeted, and immutable protection principles."
        )

        for idx, sc in enumerate(SCENARIOS_CATALOG, 1):
            with st.expander(f"📌 {idx}. {sc['name']} ({sc['category']})", expanded=(idx == 1)):
                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown(
                        f"""
                        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem; margin-bottom: 0.75rem;">
                            <strong style="color: #67e8f9;">⚙️ How the Scam Works:</strong>
                            <p style="color: #cbd5e1; font-size: 0.9rem; margin-top: 0.35rem; line-height: 1.5;">
                                {sc['how_it_works']}
                            </p>
                        </div>
                        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem;">
                            <strong style="color: #fbbf24;">🧠 Why People Fall For It:</strong>
                            <p style="color: #cbd5e1; font-size: 0.9rem; margin-top: 0.35rem; line-height: 1.5;">
                                {sc['why_people_fall_for_it']}
                            </p>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                with col_b:
                    st.markdown(
                        f"""
                        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1rem; margin-bottom: 0.75rem;">
                            <strong style="color: #f87171;">🚨 Common Warning Signs:</strong>
                            <p style="color: #fecaca; font-size: 0.9rem; margin-top: 0.35rem; line-height: 1.5;">
                                {sc['warning_signs']}
                            </p>
                        </div>
                        <div style="background-color: #111827; border: 1px solid #10b981; border-radius: 8px; padding: 1rem;">
                            <strong style="color: #34d399;">🛡️ How to Stay Protected:</strong>
                            <p style="color: #d1fae5; font-size: 0.9rem; margin-top: 0.35rem; line-height: 1.5;">
                                {sc['how_to_stay_protected']}
                            </p>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

    # =========================================================================
    # TAB 4: INTERACTIVE CHALLENGE MODE (QUIZ)
    # =========================================================================
    with tabs[3]:
        render_interactive_quiz()


def render_interactive_quiz() -> None:
    """Render the 10-question interactive UPI scam challenge quiz."""
    st.markdown("### 🏆 Interactive Challenge Mode: Test Your Cyber Instincts")
    st.write(
        "Evaluate realistic UPI payment requests and categorize each scenario as **Safe**, "
        "**Suspicious**, or **Highly Suspicious**. Track your score across 10 challenges!"
    )

    # Initialize quiz state
    if "quiz_current_q" not in st.session_state:
        st.session_state["quiz_current_q"] = 0
    if "quiz_answers" not in st.session_state:
        st.session_state["quiz_answers"] = {}
    if "quiz_submitted" not in st.session_state:
        st.session_state["quiz_submitted"] = {}

    current_idx = st.session_state["quiz_current_q"]
    total_q = len(QUIZ_QUESTIONS)

    # Progress bar
    progress_val = (current_idx + 1) / total_q
    st.progress(progress_val)
    st.caption(f"Challenge {current_idx + 1} of {total_q}")

    q = QUIZ_QUESTIONS[current_idx]
    q_id = q["id"]

    # Challenge Situation Card
    st.markdown(
        f"""
        <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 12px; padding: 1.5rem; margin: 1rem 0;">
            <div style="font-size: 0.8rem; color: #06b6d4; text-transform: uppercase; font-weight: 700; margin-bottom: 0.35rem;">
                Scenario #{q['id']}
            </div>
            <h4 style="color: #f9fafb; margin: 0 0 1rem 0; font-size: 1.15rem; line-height: 1.5;">
                {q['situation']}
            </h4>
            <div style="display: flex; gap: 1.5rem; background-color: #0b0f19; padding: 0.85rem 1rem; border-radius: 8px; font-size: 0.85rem; color: #cbd5e1;">
                <div>Payee: <strong style="color: #f3f4f6;">{q['payee_name']}</strong></div>
                <div>Amount: <strong style="color: #f3f4f6;">{q['amount']}</strong></div>
                <div>Channel: <span class="cyber-tag">{q['channel']}</span></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Options Form
    selected_option = st.radio(
        "What is your risk assessment for this transaction?",
        options=q["options"],
        index=0,
        key=f"q_radio_{q_id}"
    )

    # Submit Button
    has_submitted = st.session_state["quiz_submitted"].get(q_id, False)

    if not has_submitted:
        if st.button("🎯 SUBMIT ANSWER", key=f"btn_sub_{q_id}", use_container_width=True):
            feedback = evaluate_quiz_answer(q_id, selected_option)
            st.session_state["quiz_answers"][q_id] = feedback
            st.session_state["quiz_submitted"][q_id] = True
            st.rerun()
    else:
        # Display feedback
        feedback = st.session_state["quiz_answers"][q_id]
        if feedback["is_correct"]:
            st.success(f"🎉 Correct! Your assessment ({feedback['user_answer']}) is spot-on.")
        else:
            st.error(f"❌ Incorrect. You chose '{feedback['user_answer']}', but the correct classification is '{feedback['correct_answer']}'.")

        st.markdown(
            f"""
            <div style="background-color: #111827; border: 1px solid #1f2937; border-radius: 8px; padding: 1.25rem; margin: 1rem 0;">
                <div style="color: #67e8f9; font-weight: 700; font-size: 0.9rem; margin-bottom: 0.35rem;">💡 Educational Explanation:</div>
                <div style="color: #cbd5e1; font-size: 0.9rem; line-height: 1.5; margin-bottom: 0.75rem;">{feedback['explanation']}</div>
                <div style="color: #f87171; font-size: 0.85rem; margin-bottom: 0.5rem;">
                    <strong>Warning Indicators:</strong> {', '.join(feedback['warning_indicators'])}
                </div>
                <div style="color: #34d399; font-size: 0.85rem;">
                    <strong>Safety Rule:</strong> {feedback['recommendation']}
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

    # Navigation Controls
    col_prev, col_score, col_next = st.columns([1, 2, 1])

    with col_prev:
        if current_idx > 0:
            if st.button("⬅️ Previous Question", use_container_width=True):
                st.session_state["quiz_current_q"] = current_idx - 1
                st.rerun()

    with col_score:
        correct_count = sum(1 for f in st.session_state["quiz_answers"].values() if f.get("is_correct", False))
        answered_count = len(st.session_state["quiz_answers"])
        st.markdown(
            f"""
            <div style="text-align: center; color: #9ca3af; font-size: 0.85rem; padding-top: 0.5rem;">
                Current Score: <strong style="color: #34d399;">{correct_count}</strong> / {answered_count} answered
            </div>
            """,
            unsafe_allow_html=True
        )

    with col_next:
        if current_idx < total_q - 1:
            if st.button("Next Question ➡️", use_container_width=True):
                st.session_state["quiz_current_q"] = current_idx + 1
                st.rerun()
        else:
            if st.button("🔄 Restart Quiz", use_container_width=True):
                st.session_state["quiz_current_q"] = 0
                st.session_state["quiz_answers"] = {}
                st.session_state["quiz_submitted"] = {}
                st.rerun()

