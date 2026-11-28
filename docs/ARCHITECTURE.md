# System Architecture & Technical Specifications: UPI Fraud Shield

This document outlines the technical architecture, data pipelines, analytical fusion mechanisms, and design patterns of the **AI-Powered UPI Fraud Detection System**.

---

## 1. System Overview

UPI Fraud Shield introduces a **Pre-Transaction Cognitive Defense Architecture** designed specifically for real-time payment rails like India's Unified Payments Interface (UPI).

```
                      +------------------------------------------+
                      |         Pending UPI Transaction          |
                      |   (Amount, VPA, Time, Type, Remarks)     |
                      +------------------------------------------+
                                           │
                   ┌───────────────────────┴───────────────────────┐
                   ▼                                               ▼
    +------------------------------+               +-------------------------------+
    |  Tabular Telemetry Pipeline  |               |    NLP Social Engineering     |
    |   - Feature Engineering      |               |    - TF-IDF Vectorization     |
    |   - Ratio Calculations       |               |    - Calibrated Naive Bayes   |
    |   - Standard Scaling         |               |    - Heuristic Pattern Scans  |
    +------------------------------+               +-------------------------------+
                   │                                               │
                   ▼                                               ▼
    +------------------------------+               +-------------------------------+
    | Gradient Boosting Classifier |               |   NLP Scam Intent Classifier  |
    |  Probability Score: P_tab    |               |    Probability Score: P_nlp   |
    +------------------------------+               +-------------------------------+
                   │                                               │
                   └───────────────────────┬───────────────────────┘
                                           ▼
                      +------------------------------------------+
                      |          Dynamic Score Fusion            |
                      |  Risk = 0.60 * P_tab + 0.40 * P_nlp      |
                      +------------------------------------------+
                                           │
                                           ▼
                      +------------------------------------------+
                      |        Deterministic Safety Overrides    |
                      |  - Golden Rule: PIN to Receive = HIGH    |
                      |  - Remote Screen Sharing App = HIGH      |
                      |  - Disconnection / Coercion = HIGH       |
                      +------------------------------------------+
                                           │
                                           ▼
                      +------------------------------------------+
                      |       Pre-Authorization Advisory         |
                      |  - 5-Second Cognitive Cool-Down Nudge    |
                      |  - Plain-English Risk Explanations       |
                      |  - TreeSHAP Feature Attributions         |
                      +------------------------------------------+
                                           │
                                           ▼
                      +------------------------------------------+
                      |        Case Management & Audit Log       |
                      |  - SQLite Persistent Investigation Store |
                      |  - Forensic Timeline & Investigator Notes|
                      +------------------------------------------+
```

---

## 2. Core Subsystems

### 2.1 Dual-Signal Analytical Fusion
Unlike models that analyze only transaction amounts, our system fuses two decoupled signals:
1. **Behavioral Telemetry Model**: Uses an optimized Gradient Boosting ensemble trained on payment metrics (relative transaction amounts compared to historical 30-day averages, beneficiary account age, rapid velocity spikes, and non-standard transaction hours).
2. **NLP Social Engineering Model**: Uses a calibrated Naive Bayes classifier combined with domain-specific regex heuristics to detect scam patterns in accompanying SMS alerts, payment notes, and collect requests.

The two probabilities are fused using weighted combination:
$$\text{Risk Score} = 0.60 \times P_{\text{behavioral}} + 0.40 \times P_{\text{nlp}}$$

### 2.2 Deterministic Safety Overrides
Statistical models may occasionally exhibit uncertainty on novel adversarial text variants. To guarantee zero false negatives on critical threat vectors, the engine enforces deterministic overrides:
- **Rule 1 (Golden Rule of UPI)**: Any prompt asking the user to *enter a PIN to receive money* automatically elevates the transaction to **HIGH RISK (1.00)**.
- **Rule 2 (Remote Screen Sharing)**: Mentions of screen sharing tools (*AnyDesk, TeamViewer, RustDesk, QuickSupport*) enforce **HIGH RISK**.
- **Rule 3 (Inbound Collect Trap)**: Inbound collect requests claiming to be refunds or lottery prizes trigger immediate warnings.

### 2.3 Explainable AI (XAI)
To provide transparency and actionable guidance to end-users and fraud investigators, the system incorporates:
- **TreeSHAP Attributions**: Calculates exact Shapley values for all input features.
- **Natural Language Risk Explanations**: Converts positive SHAP contributors into plain-English warnings (e.g. *"Transaction amount is 4.8x higher than your usual transfer"*).

### 2.4 Incident Case Management & Forensic Store
All flagged transactions can be transitioned into active investigation cases stored in a local SQLite database (`data/cases.db`). The database schema supports:
- Transaction metadata and model confidence scores.
- Audit timeline capturing all state changes and triage actions.
- Investigator notes and status transitions (Open, Under Investigation, Resolved, False Positive).
- Recursive sanitization ensuring **no PINs, passwords, or personal credentials are ever stored**.
