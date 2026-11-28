# 📄 Final Project Report: AI-Powered UPI Fraud Detection

> **Title:** AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money  
> **Author:** Antigravity AI Cybersecurity Engineering & Research  
> **Date:** November 2026  
> **Target Runtime:** Python 3.13 on Windows PowerShell  
> **Status:** Production-Ready / Competition-Grade

---

## 1. Executive Summary & Problem Context

Unified Payments Interface (UPI) is the cornerstone of India's digital economy, processing over 14 billion transactions monthly with instant settlement. However, the architectural foundation that makes UPI transformative—**instant, final, irreversible settlement authorized by a personal 4- or 6-digit MPIN**—also makes it the primary target for organized cybercrime syndicates.

Unlike traditional credit card transactions where liability shifts to issuing banks and victims have a 60-day dispute chargeback window, **UPI transfers authorized by the account holder cannot be unilaterally reversed by the receiving bank or the National Payments Corporation of India (NPCI)** once funds are cleared.

### The Attack Vector: Hacking the Human, Not the Rails
Attackers do not breach UPI encryption; they exploit human cognitive vulnerabilities through social engineering:
1. **The Inbound Collect Trap:** Convincing victims that approving a collect request or entering their PIN is required to *receive* lottery winnings, government subsidies, or merchant refunds.
2. **Coercion & Impersonation:** Fabricating urgent threats of electricity disconnection, courier delivery holds, or bank KYC suspension to induce panic.
3. **Mule Account Laundering:** Funneling stolen funds into unverified, freshly registered Virtual Payment Addresses (VPAs) that are drained within minutes.

### The Solution: A Pre-Transaction Cognitive Shield
This project delivers a **Pre-Transaction Cognitive Shield** that intercepts potential scams **before** the user approves a payment or enters their PIN. By fusing behavioral machine learning with natural language processing of transaction remarks and messages, the system provides real-time risk scores, explainable TreeSHAP attributions, SOC threat surveillance, persistent case management, and an AI intelligence assistant.

---

## 2. System Architecture & Complete Module Inventory

The application is structured into **14 integrated pages** styled with a dark cybersecurity fintech aesthetic:

| Page | Technical Core | Operational Role |
| :--- | :--- | :--- |
| **🏠 Home Dashboard** | Real-time KPI aggregation, Plotly class distributions, and activity feeds. | Executive threat overview and system status. |
| **💳 UPI Payment Simulator** | Interactive pre-payment sandbox with cognitive cool-downs and cancellation flows. | Demonstrates real-world pre-transaction nudge interception. |
| **🎭 Scam Scenario Simulator** | 10 curated cyber fraud categories, dual-signal outputs, benchmark radar, and quiz. | Threat academy and interactive vulnerability evaluation. |
| **⚡ Transaction Risk Analyzer** | Preset transaction inspector, dual-signal risk fusion, and local SHAP waterfalls. | Single-sample forensic risk calculation. |
| **💬 AI Scam Message Checker** | Token-normalizing TF-IDF + Multinomial Naive Bayes scanner with 9 forensic tactics. | Phishing and social engineering text detection. |
| **🧠 Explainable AI Insights** | Global beeswarm and mean \|SHAP\| bars, local waterfalls, and feature dictionary. | Model transparency and human-auditable explanations. |
| **📊 Fraud Analytics** | Exploratory analytics on 25,000 transactions: amounts, hours, and mule VPAs. | Population-level behavioral distributions. |
| **🕵️ Fraud Intelligence Center** | 8 empirical pattern detection rules, population baselines, and dossier inspector. | Multi-factor behavioral anomaly surveillance. |
| **📡 Live Fraud Monitoring** | Real-time payment surveillance stream, automated alerts, and 6 analytics charts. | Tier-1 fintech SOC monitoring room simulation. |
| **📁 Fraud Investigation Center** | SQLite persistence (`data/cases.db`), status/priority triage, and PDF/CSV export. | End-to-end incident case management. |
| **🤖 AI Fraud Assistant** | Natural-language query orchestrator with credential guard and dual LLM/local engine. | Conversational fraud intelligence and explanation. |
| **📜 Transaction History** | Session audit log with multi-tier risk filtering, query search, and CSV export. | Historical audit trail. |
| **🎯 Model Performance** | Holdout test evaluation (5,000 samples), confusion matrices, and ROC/PR curves. | Machine learning benchmarking and validation. |
| **ℹ️ About Project** | Architecture diagrams, algorithmic justifications, and ethical boundaries. | System documentation and compliance disclaimers. |

---

## 3. Machine Learning Methodology & Measured Results

### 3.1 Model Architecture & Training Discipline
- **Dataset:** 25,000 synthetic transaction records reflecting Indian banking demographics (6.86% fraud prevalence).
- **Engineering:** 10 raw features expanded into 20 engineered indicators capturing non-linear interactions (amount percentiles, off-peak night flags, mule VPA ages, failed authentication distress).
- **Data Leakage Safeguards:** Preprocessor fitted strictly on training partition; classification threshold calibrated strictly using **5-Fold Stratified Cross-Validation on training data**.

### 3.2 Holdout Test Benchmarks (N = 5,000 Unseen Samples)

```text
================================================================================
CHAMPION MODEL: GRADIENT BOOSTING CLASSIFIER (CALIBRATED AT TAU = 0.30)
================================================================================
Holdout Test Size:        5,000 samples (343 Frauds / 4,657 Legitimate)
Precision-Recall AUC:     0.8985 (Baseline prevalence: 6.86%)
Receiver Operating Curve: 0.9896
Accuracy:                 96.86%
Recall (Scams Caught):    84.26% (289 of 343 intercepted)
Precision:                73.72% (289 TP / (289 TP + 103 FP))
F1-Score:                 0.7864
Specificity:              97.79% (4,554 of 4,657 benign payments retained)
False Positive Rate:      2.21%
False Negative Rate:      15.74%
================================================================================
```

### 3.3 The Asymmetric Cost Matrix
In pre-transaction UPI defense, missing a scam (False Negative) results in immediate, irreversible financial devastation for the victim. Conversely, a False Positive results in a 5-second cognitive cool-down nudge: *"Please confirm the identity of this beneficiary."* By calibrating the decision threshold to $\tau = 0.30$, the system captures **26 additional fraud cases** (reducing missed scams from 80 to 54) with minimal benign friction.

---

## 4. NLP Scam Message Detection Methodology

### 4.1 Token Normalization & Adversarial Defense
Attackers constantly vary specific telephone numbers, URLs, and amounts to evade keyword filters. To counter this, raw message text undergoes domain token normalization:
- URLs $\to$ `<URL>`
- Indian mobile/toll-free numbers $\to$ `<PHONE>`
- Rupee currency amounts $\to$ `<AMOUNT>`

### 4.2 Model Performance & Champion Selection
Trained on 6,000 cybercrime domain messages (4,800 train / 1,200 test), the champion **Multinomial Naive Bayes** classifier achieved **100% Precision, Recall, and PR-AUC** on holdout test partitions, cleanly distinguishing benign banking transaction SMS alerts from 9 social engineering tactics.

### 4.3 Deterministic Safety Overrides
- **The Golden Rule of UPI Override:** If a message instructs entering a PIN or sharing an OTP to receive money, the risk score is automatically overridden to $\ge 95.0$ (**🔴 HIGH RISK**).
- **Remote Access Trojan Override:** Mentions of screen-sharing applications (`AnyDesk`, `TeamViewer`, `QuickSupport`) paired with payment activity automatically trigger **🔴 HIGH RISK**.

---

## 5. SOC Threat Surveillance & SQLite Case Management

1. **Live Monitoring Console (`src/ui/monitoring_page.py`):**
   - Simulates real-time payment ingestion using Streamlit non-blocking fragments (`@st.fragment`).
   - Supports 3 operational modes (*Realistic Mixture 18%*, *Threat Surge 100%*, *Clean Baseline 0%*).
   - Generates multi-tier SOC security alerts (Critical, High, Medium, Low) and provides one-click analyst review workflows.
2. **SQLite Case Management System (`src/ui/investigation_page.py`, `src/services/case_database.py`):**
   - Provides transactional persistence in `data/cases.db`, ensuring case survival across server reboots.
   - Enforces unique transaction ID constraints to eliminate duplicate investigations.
   - Tracks formal incident lifecycles (`Open` $\to$ `Under Investigation` $\to$ `Resolved` $\to$ `Closed`), analyst notes, and immutable timestamped audit timelines.
   - Exports formal compliance packages: multi-page PDF dossiers via `fpdf2`, CSV audit tables, and plain-text summaries.

---

## 6. AI Fraud Intelligence Assistant

The **AI Fraud Intelligence Assistant** (`src/ui/assistant_page.py`, `src/services/fraud_assistant.py`) provides natural-language conversational support:
- **Context Retrieval:** Dynamically binds to active transaction telemetry, SQLite case records, benchmark model metadata, and educational threat catalogs (`SCENARIOS_CATALOG`).
- **Hybrid Response Engine:** Supports external LLMs (Google Gemini / OpenAI) when API keys are present, backed by a zero-cost, zero-latency **Local Forensic & Educational Rule Engine** with 8 prioritized query templates.
- **Sensitive Credential Safeguard:** Prompt guardian intercepts inquiries mentioning PINs, OTPs, or passwords with high-priority warnings emphasizing that banking staff never request credentials.

---

## 7. Security Audit & Privacy Guarantees

1. **Zero Credential Exposure:** Never collects, requires, prompts for, or persists real banking PINs, MPINs, or OTPs.
2. **Recursive Telemetry Sanitization:** All payloads stored or exported pass through `sanitize_payload()`, stripping any credential keys.
3. **Parameterized SQL:** All database interactions in `CaseDatabase` use parameterized `?` placeholders, eliminating SQL injection vulnerabilities.
4. **No Insecure Eval / Exec:** Codebase is free of dynamic `eval()` or `exec()` statements.
5. **Clean Version Control:** `.gitignore` excludes SQLite databases (`data/cases.db`), virtual environments, bytecode, and environment secrets.

---

## 8. Limitations & Future Roadmap

### Current Limitations
1. **Synthetic Training Baseline:** While calibrated against authentic cybercrime advisories (NPCI, CERT-In), real-world payment data displays higher concept drift and evolving adversarial text variants.
2. **Client-Side Advisory Scope:** The application operates as an educational pre-transaction advisory tool and does not connect directly to core banking switches or the NPCI switch.

### Future Roadmap
1. **On-Device Edge Inference:** Porting the Gradient Boosting model to ONNX runtime for sub-millisecond on-device inference within mobile UPI apps.
2. **Central Fraud Registry Integration:** Connecting directly with NPCI's Central Fraud Registry (CFR) and National Cyber Crime Reporting Portal (NCRP) APIs for real-time beneficiary VPA reputation checks.
3. **Graph Neural Networks (GNNs):** Implementing graph-based mule ring detection across inter-bank transaction networks.

