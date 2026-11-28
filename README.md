# 🛡️ AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money

[![Python 3.13 Compatible](https://img.shields.io/badge/Python-3.13-blue.svg)](https://www.python.org/)
[![Tests](https://img.shields.io/badge/Pytest-190%2F190%20Passed-success.svg)](#-15-testing-instructions)
[![Docker](https://img.shields.io/badge/Docker-Production%20Ready-2496ED.svg)](DEPLOYMENT.md)
[![Code Quality](https://img.shields.io/badge/Ruff-Passed-brightgreen.svg)](https://github.com/astral-sh/ruff)
[![Explainability](https://img.shields.io/badge/XAI-TreeSHAP-orange.svg)](#-11-explainable-ai)
[![UI Framework](https://img.shields.io/badge/UI-Streamlit%2014%20Pages-red.svg)](https://streamlit.io/)
[![Database](https://img.shields.io/badge/Persistence-SQLite3-brightgreen.svg)](#-5-key-features)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Competition%20Ready-success.svg)](#)

> **A Pre-Transaction Cognitive Shield that intercepts Unified Payments Interface (UPI) scams before user authorization.**

---

## 📌 2. Project Overview

**UPI Fraud Shield** is an enterprise-grade cybersecurity and fraud intelligence platform designed to protect consumers against social engineering, phishing, coercion, and payment traps. Unlike traditional financial fraud detection systems that focus on post-transaction dispute resolution and card chargebacks, this system operates **pre-transaction**—intervening directly at the client application layer *before* the user authorizes a transfer with their personal 4- or 6-digit MPIN.

The platform combines machine learning behavioral telemetry, NLP social engineering classifiers, TreeSHAP explainability, and deterministic domain security rules into a cohesive 14-page fintech interface.

---

## ⚠️ 3. Problem Statement: The Irreversible Reality of UPI

The Unified Payments Interface (UPI), developed by the National Payments Corporation of India (NPCI), processes over 14 billion transactions monthly. However, the architectural attribute that makes UPI revolutionary—**instant, final, irreversible settlement authorized by a personal MPIN**—also makes it the primary attack vector for cybercrime syndicates.

### The Asymmetric Attack Surface: Hacking the Human
Attackers rarely breach cryptographic transaction rails or bank servers; they exploit human cognitive vulnerabilities:
1. **The Inbound Collect Trap:** Convincing victims that approving an inbound collect request or entering their PIN is required to *receive* lottery winnings, cashback, or merchant refunds.
2. **Urgency & Psychological Coercion:** Fabricating threats of immediate electricity disconnection, bank account deactivation, or police warrants to panic the user.
3. **Mule Account Velocity Drains:** Siphoning funds across newly registered Virtual Payment Addresses (VPAs) that are emptied through ATM withdrawals within minutes.

Once a victim enters their PIN, the transfer is legally authorized and finalized. **Recovery of funds is nearly impossible.**

---

## 🎯 4. Project Objectives

1. **Pre-Authorization Cognitive Defense:** Intercept fraudulent transfers before money leaves the victim's account.
2. **Dual-Signal Analytical Fusion:** Synthesize tabular transaction telemetry (amounts, VPA ages, velocities, payment rails) with NLP text analysis of accompanying SMS and payment remarks.
3. **Explainable AI (XAI):** Convert black-box ensemble tree decisions into human-auditable Shapley value attributions and plain-English risk factors.
4. **Deterministic Security Overrides:** Implement non-negotiable safety mandates (e.g., the Golden Rule of UPI) that elevate critical scam tactics to High Risk regardless of statistical edge cases.
5. **Full Operational Ecosystem:** Provide a client simulator, SOC surveillance monitoring, SQLite persistent case management, and an interactive AI Fraud Assistant.

---

## 🚀 5. Key Features

- **Dual-Signal Inference Engine:** Combines Gradient Boosting telemetry evaluation ($P_{\text{behavioral}}$) with sublinear TF-IDF + Calibrated Naive Bayes ($P_{\text{nlp}}$).
- **Pre-Payment 5-Second Cognitive Nudge:** Displays an urgent warning screen with an intentional delay to disrupt emotional coercion and impulse authorization.
- **TreeSHAP Explainability:** Local waterfall plots and global feature attribution showing exactly why a payment is flagged.
- **10 Curated Scam Scenarios:** Interactive simulation academy covering Electricity Bill, Fake KYC, Inbound Collect, Remote Support (AnyDesk), and Police Impersonation.
- **SOC Live Surveillance Feed:** Simulated fintech security operations center monitoring high-velocity transactions in real time.
- **Forensic Case Management:** SQLite-backed incident investigation system (`data/cases.db`) with timeline tracking, investigator notes, and downloadable PDF dossiers.
- **AI Fraud Assistant:** Conversational query engine with credential-guarding defenses adhering to the Golden Rule of UPI.
- **Production Containerization:** Python 3.13-slim Docker image with non-root security (`appuser`, UID 1000) and automated health check probes.

---

## 📸 6. Screenshots & Visual Interface

Visual documentation and capture checklists are organized in **[`docs/screenshots/`](file:///c:/Users/Purushottam/OneDrive/Desktop/scam/docs/screenshots/README.md)**.

| View | Module Name | Primary Interface Elements |
| :--- | :--- | :--- |
| `01_home_dashboard.png` | **Home Dashboard** | Executive KPI metric cards, threat distribution donut charts, recent high-risk interceptions. |
| `02_transaction_analyzer.png` | **Transaction Risk Analyzer** | Parameter input form, dynamic risk gauge, confidence intervals, 5-second cognitive cool-down nudge. |
| `03_message_checker.png` | **AI Scam Message Checker** | NLP threat classifier, highlighted social engineering keywords, tactic classification tags. |
| `04_explainable_ai.png` | **Explainable AI Insights** | TreeSHAP waterfall plots, global feature importance bars, plain-English factor translations. |
| `05_fraud_intelligence.png` | **Fraud Intelligence Center** | Behavioral pattern anomaly detector, velocity drain flags, NetworkX mule relationship graph. |
| `06_live_monitoring.png` | **Live Fraud Monitoring** | Real-time simulated SOC event stream, pause/resume controls, real-time risk distribution. |
| `07_investigation_center.png` | **Fraud Investigation Center** | Case triage board, status filtering (Open/Resolved), forensic timeline, PDF report generator. |
| `08_ai_assistant.png` | **AI Fraud Assistant** | Natural-language query interface, prompt injection guardrails, Golden Rule defensive alerts. |

*To populate or update screenshots, follow the manual checklist and capture instructions in [`docs/screenshots/README.md`](file:///c:/Users/Purushottam/OneDrive/Desktop/scam/docs/screenshots/README.md).*

---

## 🏛️ 7. System Architecture

Complete architectural diagrams and specifications are detailed in **[`docs/ARCHITECTURE.md`](file:///c:/Users/Purushottam/OneDrive/Desktop/scam/docs/ARCHITECTURE.md)**.

```text
                                  [ User Transaction Input ]
                                              │
                       ┌──────────────────────┴──────────────────────┐
                       ▼                                             ▼
           [ Tabular Telemetry ]                             [ Payment Note / SMS ]
   (Amount, VPA Age, Hour, Rail, Flags)              (Urgency keywords, Scam patterns)
                       │                                             │
                       ▼                                             ▼
           [ Behavioral ML Model ]                        [ NLP Text Classifier ]
          (Gradient Boosting Trees)                     (TF-IDF + Multinomial NB)
                       │                                             │
            Behavioral Score (0 - 1)                          Text Score (0 - 1)
                       │                                             │
                       └──────────────────────┬──────────────────────┘
                                              ▼
                                   [ Hybrid Risk Fusion ]
                                              │
                             + Deterministic Domain Overrides
                                (PIN to receive = 95.0+ High)
                                              │
                                              ▼
                                [ Composite Risk Rating ]
                               🟢 SAFE | 🟡 SUSPICIOUS | 🔴 HIGH RISK
                                              │
                                              ▼
                             [ TreeSHAP Explainability Engine ]
                             (Local Waterfall + Human Nudges)
                                              │
                                              ▼
                               [ Streamlit Alert Shield ]
                                              │
                       ┌──────────────────────┴──────────────────────┐
                       ▼                                             ▼
          [ Live SOC Monitoring Feed ]                  [ SQLite Case Database ]
             (500 Txn FIFO Stream)                          (data/cases.db)
```

---

## 🛠️ 8. Technology Stack

- **Core Runtime:** Python 3.13 (`3.13.9`)
- **Data Engineering:** Pandas (`2.2.3`), NumPy (`2.1.0`)
- **Machine Learning:** Scikit-Learn (`1.5.2`), Imbalanced-Learn (`0.12.4`), Joblib (`1.4.2`)
- **Explainable AI (XAI):** TreeSHAP (`shap 0.54.1`) with zero-compiler marginal fallback
- **Natural Language Processing:** Sublinear TF-IDF, NLTK (`3.9.1`), Regular Expressions
- **Web Application:** Streamlit (`1.39.0+`) with custom cybersecurity dark theme CSS
- **Interactive Visualizations:** Plotly (`5.24.1`), Matplotlib (`3.9.2`), Seaborn (`0.13.2`)
- **Forensic Reporting:** `fpdf2` (`2.8.0`) for PDF audit dossier generation
- **Database & Persistence:** SQLite3 with parameterized queries and payload sanitization
- **Containerization:** Docker Engine, Docker Compose, `python:3.13-slim`
- **Testing & Quality:** Pytest (`8.3.3+`), Ruff (`0.7.0+`)

---

## 📊 9. Machine Learning Methodology

### 9.1 Champion Architecture: Gradient Boosting Classifier
- **Holdout Test Dataset:** 5,000 samples (343 frauds = 6.86% prevalence, 4,657 legitimate = 93.14%).
- **Calibrated Cutoff Threshold:** $\tau = 0.30$ (Tuned strictly via 5-Fold Stratified Cross-Validation on training folds to prevent data leakage).

### 9.2 Measured Holdout Performance Comparison

| Metric | Default ($\tau = 0.50$) | Calibrated ($\tau = 0.30$) | Operational Impact |
| :--- | :---: | :---: | :--- |
| **Recall (Scams Caught)** | **76.68%** | **84.26%** | **+7.58% more frauds intercepted** (missed scams reduced from 80 to 54). |
| **Precision (Alarm Trust)** | 82.70% | 73.72% | Calibrated user friction (7.4 of 10 alerts confirmed fraud). |
| **F1-Score** | 0.7958 | 0.7864 | Optimal balance under extreme class imbalance. |
| **PR-AUC (Precision-Recall AUC)** | **0.8985** | **0.8985** | Area under the PR curve across all operating thresholds. |
| **ROC-AUC** | **0.9896** | **0.9896** | Exceptional discriminative power. |
| **Specificity** | 98.82% | 97.79% | 4,554 of 4,657 benign transfers process without friction. |
| **False Positive Rate (FPR)** | 1.18% | 2.21% | Only 2.2% of routine transfers receive a verification prompt. |
| **False Negative Rate (FNR)** | 23.32% | **15.74%** | **Missed fraud rate reduced by 32.5%**. |
| **Overall Accuracy** | 97.30% | 96.86% | High accuracy without synthetic inflation. |

### 9.3 Confusion Matrix ($\tau = 0.30$, Holdout N = 5,000)
```text
                         Actual Legitimate (0)     Actual Fraud (1)
Predicted Legitimate (0)       4,554 (TN)               54 (FN)
Predicted Fraud (1)             103 (FP)               289 (TP)
```

---

## 💬 10. NLP Implementation

### 10.1 Phishing Token Normalization
To prevent attackers from evading detection through trivial substitutions, text undergoes token normalization:
- URLs $\to$ `<URL>`
- Indian mobile / toll-free numbers $\to$ `<PHONE>`
- Rupee amounts $\to$ `<AMOUNT>`

### 10.2 Model Architecture & Performance
- **Model:** Multinomial Naive Bayes (MNB) with sublinear TF-IDF (1,339 unigrams and bigrams).
- **Holdout Test Results (N = 1,200):** **100.0% Accuracy, 100.0% Precision, 100.0% Recall, 1.000 PR-AUC**.
- **9 Forensic Tactic Categories:** UPI PIN Credential Theft, Fake KYC Suspension, Electricity Bill Disconnection, Lottery/Prize Lures, Fake Cashback/Refunds, Remote Access Trojans, Fake Customer Support, Urgent Coercion, Suspicious Links/QR Traps.

### 10.3 The Golden Rule of UPI
> **"You NEVER need to enter your UPI PIN to RECEIVE money. UPI PIN is only entered to PAY."**

Any prompt attempting to coerce the user into entering their PIN to claim a prize or receive funds automatically triggers the **Golden Rule Override**, forcing the composite risk score to $\ge 95.0$ (**🔴 HIGH RISK**).

---

## 🧠 11. Explainable AI (XAI)

1. **TreeSHAP Integration:** Decomposes complex ensemble tree decisions into additive Shapley values ($\sum \phi_i + \phi_0 = f(x)$).
2. **Cognitive Factor Translation:** Automatically translates technical feature values into plain-language explanations (e.g. converting `receiver_age_days = 4` to *"Beneficiary VPA registered only 4 days ago (mule account signature)"*).
3. **Visualizations:**
   - **Local Waterfall Plots:** Visualizes step-by-step contribution from population baseline log-odds to final prediction.
   - **Global Beeswarm & Mean \|SHAP\| Bars:** Ranks features by dataset-wide significance (`COLLECT_REQUEST` rail = 50.81%, `suspicious_message` = 13.95%, `suspicious_activity_score` = 10.88%).
4. **Zero-Compiler Marginal Fallback:** If the binary C-extension for `shap` is unavailable, the engine automatically engages a built-in Marginal Perturbation Fallback measuring local probability deltas with 100% uptime.

---

## 💻 12. Installation Instructions

Execute these commands in Windows PowerShell (or Bash on Linux/macOS) to set up your environment:

### Step 1: Clone Repository
```powershell
git clone https://github.com/<YOUR_USERNAME>/<YOUR_REPOSITORY>.git
cd <YOUR_REPOSITORY>
```

### Step 2: Create Python 3.13 Virtual Environment
```powershell
py -3.13 -m venv .venv
```

### Step 3: Activate Virtual Environment
```powershell
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# Linux / macOS:
source .venv/bin/activate
```

### Step 4: Install Dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-dev.txt
```

### Step 5: Verify Environment & Health
```powershell
python healthcheck.py --preflight
```
*Expected Output: `STATUS: SYSTEM HEALTHY (Exit Code 0)`*

---

## 🚀 13. Execution Instructions

Launch the complete 14-page Streamlit application:

```powershell
streamlit run app.py
```

The application will start and open automatically in your default browser at:
`http://localhost:8501`

---

## 🐳 14. Docker Instructions

Complete containerization guidelines and cloud host comparisons are documented in **[`DEPLOYMENT.md`](file:///c:/Users/Purushottam/OneDrive/Desktop/scam/DEPLOYMENT.md)**.

### Quick Start with Docker Compose:
```powershell
# 1. Copy environment template
Copy-Item .env.example .env

# 2. Build and start container in detached mode with persistent volume
docker compose up -d --build

# 3. Verify container health status
docker compose ps

# 4. View live logs
docker compose logs -f upi-fraud-shield
```

### Direct Docker CLI:
```powershell
docker build -t upi-fraud-shield:latest .
docker run -d -p 8501:8501 -v upi_cases_data:/app/data --name upi-fraud-shield upi-fraud-shield:latest
```

---

## 🧪 15. Testing Instructions

Run the complete regression test suite across all 18 test modules:

```powershell
py -3.13 -m pytest tests/
```

**Test Execution Outcome:**
```text
============================= test session starts =============================
platform win32 -- Python 3.13.9, pytest-8.4.2
collected 190 items

tests\test_assistant.py ............                                     [  6%]
tests\test_dataset.py .....                                              [  8%]
tests\test_deployment.py .........                                       [ 13%]
tests\test_eda.py .........                                              [ 18%]
tests\test_edge_cases.py .....................                           [ 29%]
tests\test_end_to_end_integration.py ...                                 [ 31%]
tests\test_explainability.py ........                                    [ 35%]
tests\test_feature_engineering.py ........                               [ 39%]
tests\test_fraud_detector.py .........                                   [ 44%]
tests\test_fraud_intelligence.py ........                                [ 48%]
tests\test_investigation.py ...........                                  [ 54%]
tests\test_message_analyzer.py .............                             [ 61%]
tests\test_model_evaluation.py .....                                     [ 63%]
tests\test_model_training.py .....                                       [ 66%]
tests\test_monitoring.py .........                                       [ 71%]
tests\test_preprocessing.py ...........                                  [ 76%]
tests\test_scenarios.py ........                                         [ 81%]
tests\test_security.py ..................                                [ 90%]
tests\test_simulator.py ........                                         [ 94%]
tests\test_ui.py ..........                                              [100%]

============================ 190 passed in 11.90s =============================
```

---

## 📂 16. Dataset Information

All datasets provided in this repository are **100% synthetic research data** calibrated to public cybersecurity advisories published by the National Payments Corporation of India (NPCI), CERT-In, and the Reserve Bank of India (RBI). Zero real personal banking records or live customer identities are contained in these files.

1. **Transaction Telemetry Dataset (`data/raw/upi_transactions.csv`):**
   - **Sample Size:** 25,000 transactions.
   - **Prevalence:** 1,716 fraud attempts (6.86%), 23,284 legitimate transfers (93.14%).
   - **Features (12):** `transaction_id`, `transaction_amount`, `transaction_type` (P2P, P2M, COLLECT_REQUEST), `transaction_hour`, `sender_transaction_count`, `receiver_age_days`, `is_new_receiver`, `location_mismatch`, `failed_attempts`, `device_change`, `suspicious_message`, `is_fraud`.
2. **Scam Messages Dataset (`data/raw/upi_scam_messages.csv`):**
   - **Sample Size:** 6,000 text messages.
   - **Distribution:** 3,612 benign notifications (60.2%), 2,388 scam lures (39.8%).
   - **Categories:** Legitimate banking alerts, UPI PIN theft, Fake customer care, Fake cashback rewards, Urgent legal coercion, Electricity disconnection notices, Lottery prizes, Fake KYC updates, Suspicious QR traps, Malicious APK payment links.

---

## ⚠️ 17. Limitations

1. **Synthetic Telemetry Baseline:** While calibrated to real-world threat patterns, live payment switches exhibit dynamic concept drift and linguistic variations not present in static training corpora.
2. **Client-Side Advisory Scope:** The application operates as an educational pre-transaction advisory tool and does not connect directly to core banking switches or the NPCI switch.
3. **In-Session State Retention:** Transient session histories reset on browser refresh; persistent investigation cases are stored in local SQLite (`cases.db`).

---

## 🔮 18. Future Scope

1. **On-Device Edge Inference:** Porting the Gradient Boosting model to ONNX runtime for sub-millisecond execution directly within mobile banking and UPI client applications.
2. **Central Fraud Registry Integration:** Connecting with NPCI's Central Fraud Registry (CFR) and National Cyber Crime Reporting Portal (NCRP) APIs for real-time beneficiary reputation scoring.
3. **Graph Neural Networks (GNNs):** Implementing graph-based mule account cluster detection across inter-bank transaction networks.

---

## 🤝 19. Contribution Guidelines

Contributions, bug reports, and suggestions are welcome! Please review our **[`CONTRIBUTING.md`](file:///c:/Users/Purushottam/OneDrive/Desktop/scam/CONTRIBUTING.md)** for:
- Code of Conduct and Zero-Credential Guarantee
- Development setup and branch naming conventions
- Quality gates: Ruff linting (`ruff check src tests`) and Pytest execution (`pytest tests/`)
- Pull Request submission standards

For security vulnerability disclosures, please review our **[`SECURITY.md`](file:///c:/Users/Purushottam/OneDrive/Desktop/scam/SECURITY.md)**.

---

## 📄 20. License & Disclaimers

### License
This project is licensed under the **MIT License**. See the **[`LICENSE`](file:///c:/Users/Purushottam/OneDrive/Desktop/scam/LICENSE)** file for full terms and third-party notices.

### Important Ethical & Operational Disclaimer
1. **Advisory Tool Only:** This software is an educational, pre-transaction advisory tool. It does **not** claim to block banking transactions directly at the NPCI/PSP switch level.
2. **Zero Credential Exposure:** This project **never** collects, requires, handles, or stores real banking credentials, OTPs, or UPI PINs.
3. **Synthetic / Public Data:** All demonstrations, training data, and simulated accounts are based on synthetic, sanitized profiles designed to mimic realistic behavioral patterns.
4. **Educational Scenario Simulations:** All scenario evaluations, risk scores, and quiz challenges in the Scam Scenario Simulator are synthetic educational models designed to teach proactive threat identification and do not constitute verified real-world forensic or legal classifications.
5. **Live Monitoring Simulation:** The Live Fraud Monitoring Console simulates incoming UPI transactions using synthetic parameters. It does not monitor real bank accounts, connect to genuine UPI payment rails, or execute actual financial transactions.
6. **Case Management & Forensic Workflow:** The Fraud Investigation Center provides an educational simulation of SOC incident management and case triage. Opening an inquiry, assigning a priority, or recording findings does not constitute legal action, law enforcement reporting, or verified criminal accusation.
7. **AI Fraud Intelligence Assistant:** The conversational assistant provides natural-language interpretations of model outputs and cybersecurity education. All model risk scores are probabilistic statistical estimates and should not be construed as definitive fraud determinations or financial advice.
