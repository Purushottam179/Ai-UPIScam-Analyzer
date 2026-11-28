"""
About Project Page for Streamlit Dashboard.
Comprehensive project documentation, architecture, algorithms, limitations, and future roadmap.
"""

import streamlit as st
from src.ui.components import render_header, render_golden_rule_banner


def render_about_page() -> None:
    """Render the About Project documentation page."""
    render_header(
        title="About the UPI Fraud Prevention Project",
        subtitle="Architecture, machine learning methodology, explainability principles, and ethical boundaries",
        icon="ℹ️"
    )

    render_golden_rule_banner()

    tabs = st.tabs([
        "🎯 Executive Overview",
        "🏛️ System Architecture",
        "⚙️ ML & NLP Methodologies",
        "⚠️ Limitations & Future Scope"
    ])

    # Tab 1: Executive Overview
    with tabs[0]:
        st.markdown(
            """
            ### 📌 Problem Context: The UPI Authentication Paradox
            India's Unified Payments Interface (UPI) processes billions of instant retail transactions every month.
            Unlike traditional credit card transactions that offer 30-day dispute windows and chargeback mechanisms,
            **UPI transfers authenticated via a 4- or 6-digit MPIN are instant and irreversible**. Once money leaves
            the user's bank account, recovery is near impossible.
            
            Attackers rarely attack the cryptographic security of the UPI switch. Instead, they **hack the human**
            through psychological pressure and social engineering:
            1. **Inbound Collect Requests:** Tricking users into believing that typing their UPI PIN is required to *receive* lottery prizes, tax refunds, or cashbacks.
            2. **Urgency & Impersonation:** Threatening immediate power disconnection, SIM deactivation, or bank account freezes.
            3. **Remote Control Trojans:** Convincing victims to install AnyDesk, TeamViewer, or QuickSupport to 'assist' with a refund.
            4. **Mule Account Drains:** Siphoning funds across unverified, disposable VPAs registered days earlier.

            ### 🎯 Project Objectives
            - **Pre-Payment Cognitive Shield:** Intervene *before* the user authenticates an irreversible payment.
            - **Dual-Signal Risk Engine:** Fuse behavioral transaction telemetry with NLP scam message analysis.
            - **Decision Threshold Optimization:** Calibrate decision boundaries on holdout PR-AUC to catch maximum frauds with minimal false alarms.
            - **Explainable Artificial Intelligence (SHAP):** Provide transparent, game-theoretic justifications for every alert.
            - **Privacy by Design:** Zero real banking credentials, passwords, or PINs are captured or stored.
            """
        )

    # Tab 2: Architecture
    with tabs[1]:
        st.markdown("### 🏛️ Dual-Signal Pre-Transaction Architecture")
        st.markdown(
            """
            ```text
                                           [ User / App Input ]
                                                    │
                             ┌──────────────────────┴──────────────────────┐
                             ▼                                             ▼
                 [ Behavioral Telemetry ]                         [ Payment Remark / SMS ]
         (Amount, Rail, Velocity, Hour, Recipient)          (Urgency keywords, Phishing lures)
                             │                                             │
                             ▼                                             ▼
                 [ Feature Engineering ]                         [ Domain Text Normalizer ]
         (8 engineered interaction features)                 (<URL>, <PHONE>, <AMOUNT> tokens)
                             │                                             │
                             ▼                                             ▼
                [ Champion Gradient Boost ]                      [ TF-IDF + MultinomialNB ]
               (Trained with τ = 0.30 Cutoff)                    (Unigrams + Bigrams, 1339 n-grams)
                             │                                             │
                  Behavioral Prob (0 - 1)                           Scam Prob (0 - 1)
                             │                                             │
                             └──────────────────────┬──────────────────────┘
                                                    ▼
                                          [ Hybrid Risk Scoring ]
                                                    │
                                  + Deterministic Domain Safety Overrides
                                  (PIN-to-Receive / Remote Access Trojans)
                                                    │
                                                    ▼
                                       [ Tri-Tier Risk Rating ]
                                      SAFE  |  SUSPICIOUS  |  HIGH RISK
                                                    │
                                                    ▼
                                       [ TreeSHAP Explainability ]
                                     (Local Waterfall + Human Nudges)
                                                    │
                                                    ▼
                                          [ Streamlit Dashboard ]
            ```
            """
        )

    # Tab 3: ML & NLP
    with tabs[2]:
        st.markdown(
            r"""
            ### ⚙️ Machine Learning & NLP Algorithms
            
            #### 1. Champion Model: Gradient Boosting Classifier
            - **Algorithm:** Gradient Boosting (`GradientBoostingClassifier`) with shallow decision trees (`max_depth=4`, `n_estimators=150`, `learning_rate=0.1`).
            - **Why it Won:** Achieved champion status on 5-fold cross-validation with **0.8969 PR-AUC** (Precision-Recall Area Under Curve), significantly outperforming Decision Trees and Logistic Regression.
            - **Threshold Calibration:** Default 0.50 threshold yielded 76.68% recall. Calibrating to **$\tau = 0.30$** on cross-validation folds elevated recall to **84.26%** with 97.79% specificity.

            #### 2. Scam Message Detector: Multinomial Naive Bayes + TF-IDF
            - **Text Normalization:** Replaces arbitrary links with `<URL>`, phone numbers with `<PHONE>`, and currency with `<AMOUNT>`.
            - **Vocabulary:** 1,339 unigrams and bigrams with sublinear term-frequency scaling.
            - **Model:** Multinomial Naive Bayes with Laplace smoothing ($\alpha = 0.1$), achieving 100% precision and recall on the 1,200 holdout SMS test corpus.

            #### 3. Explainable AI: TreeSHAP
            - Uses exact tree-path traversal to compute Shapley additive values $\phi_i(x)$ satisfying efficiency, symmetry, additivity, and dummy player axioms.
            - Seamlessly provides a model-agnostic marginal attribution fallback when optional compiled dependencies are unavailable.
            """
        )

    # Tab 4: Limitations
    with tabs[3]:
        st.markdown(
            """
            ### ⚠️ Operational Limitations
            1. **Advisory Screening Only:** This application is a client-side advisory tool. It does **not** communicate with NPCI, bank core banking systems, or PSP switches, and cannot directly freeze bank accounts.
            2. **Synthetic Telemetry Calibration:** Real-world banking transaction data is heavily protected under banking secrecy laws. Model training was conducted on structured synthetic telemetry calibrated against published NPCI and RBI fraud patterns.
            3. **English Language Focus:** The current NLP model is optimized for English, Hinglish, and Romanized Indian scam SMS alerts. Native regional scripts (Devanagari, Tamil, Telugu, Bengali) require multi-lingual tokenization expansion.

            ### 🚀 Future Roadmap
            - **Graph Neural Networks (GNN):** Integrate recipient VPA transitivity graphs to expose complex multi-hop money-mule syndicates.
            - **On-Device Offline Inference:** Compile the champion model and vectorizer to ONNX/TFLite for ultra-low latency (<5ms) on-device Android/iOS mobile execution.
            - **Multilingual Indic LLM Verification:** Expand text heuristics to regional Indic languages with phonetic transliteration matching.
            - **Biometric Keystroke Dynamics:** Analyze typing cadence and jitter during PIN entry to detect caller-coerced payments under duress.
            """
        )

