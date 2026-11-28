# 🏛️ System Architecture: AI-Powered UPI Fraud Detection

> **AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money**  
> *A Pre-Transaction Cognitive Nudge and Threat Surveillance Platform*

---

## 1. High-Level Architectural Overview

The **AI-Powered UPI Fraud Detection System** is an end-to-end cybersecurity intelligence platform designed to protect users against social engineering, phishing, and coercion before payment authorization occurs. 

Unlike traditional card-network fraud solutions that rely on post-transaction chargebacks, **UPI transfers authorized via a 4- or 6-digit MPIN are instant and final**. Consequently, fraud defense must operate **pre-authorization** at the client application layer through explainable cognitive nudges.

```mermaid
flowchart TD
    subgraph ClientLayer ["Client & User Interaction Layer"]
        User["User Initiates Payment"]
        App["Streamlit Fintech Dashboard (14 Pages)"]
        Simulator["UPI Payment Simulator"]
        WarningBanner["Tri-Tier Cognitive Alert Shield"]
    end

    subgraph DualEngine ["Dual-Signal Pre-Transaction Intelligence"]
        subgraph BehavioralML ["Behavioral Telemetry Engine"]
            InputTabular["Tabular Features (Amount, VPA Age, Hour, Rail)"]
            Prep["ColumnTransformer (RobustScaler, OHE)"]
            FE["Feature Engineering Pipeline (20 Attributes)"]
            GBM["Champion Gradient Boosting (tau = 0.30)"]
            TreeSHAP["TreeSHAP Explainer Engine"]
        end

        subgraph NLPMessage ["NLP Scam Detection Engine"]
            InputText["Payment Remark / Inbound SMS"]
            Norm["Phishing Token Normalization (<URL>, <PHONE>, <AMOUNT>)"]
            TFIDF["TF-IDF Unigram/Bigram Vectorizer (1,339 terms)"]
            MNB["Multinomial Naive Bayes Classifier"]
            TacticRules["9 Forensic Social Engineering Tactic Rules"]
            GoldenRule["Golden Rule of UPI Override (PIN to Receive)"]
        end
    end

    subgraph FusionLayer ["Risk Fusion & Decision Engine"]
        RiskScore["RiskScoringService (Weighted Fusion Matrix)"]
        OverrideLogic{"Critical Domain Override Triggered?"}
        HighRisk["🔴 HIGH RISK (Score >= 70 | Golden Rule)"]
        Suspicious["🟡 SUSPICIOUS (Score 30 - 69)"]
        Safe["🟢 SAFE ROUTINE (Score < 30)"]
    end

    subgraph EnterpriseOps ["SOC Monitoring, Case Management & AI Assistant"]
        Monitoring["Live Threat Stream Surveillance (500 Txn FIFO)"]
        SQLiteDB[("SQLite Persistence Layer (data/cases.db)")]
        CaseMgmt["FraudCaseManager (Triage, Notes, SLA)"]
        ReportGen["InvestigationReportGenerator (PDF, CSV, TXT)"]
        Assistant["AI Fraud Intelligence Assistant (Hybrid Engine)"]
    end

    User --> App
    App --> Simulator
    Simulator --> InputTabular
    Simulator --> InputText

    InputTabular --> Prep --> FE --> GBM
    GBM --> TreeSHAP
    GBM --> RiskScore

    InputText --> Norm --> TFIDF --> MNB
    InputText --> TacticRules --> GoldenRule
    MNB --> RiskScore
    GoldenRule --> OverrideLogic

    TreeSHAP --> RiskScore
    RiskScore --> OverrideLogic

    OverrideLogic -- Yes --> HighRisk
    OverrideLogic -- No --> HighRisk
    OverrideLogic -- No --> Suspicious
    OverrideLogic -- No --> Safe

    HighRisk --> WarningBanner
    Suspicious --> WarningBanner
    Safe --> WarningBanner

    WarningBanner --> Monitoring
    Monitoring --> SQLiteDB
    SQLiteDB --> CaseMgmt
    CaseMgmt --> ReportGen
    CaseMgmt --> Assistant
```

---

## 2. Multi-Tier Subsystem Specifications

### 2.1 Dual-Signal Pre-Transaction Intelligence Pipeline

The engine evaluates every transaction across two orthogonal, independent analytical signals:

1. **Behavioral Telemetry Signal (Tabular ML):**
   - **Ingestion:** 10 base parameters (`transaction_amount`, `transaction_type`, `transaction_hour`, `sender_transaction_count`, `receiver_age_days`, `is_new_receiver`, `location_mismatch`, `failed_attempts`, `device_change`, `suspicious_message`).
   - **Feature Expansion:** Expands to 20 engineered indicators, including `high_amount_flag`, `night_transaction`, `receiver_risk`, `transaction_frequency_risk`, `failed_attempt_risk`, `device_location_risk`, `new_receiver_high_amount`, and `suspicious_activity_score`.
   - **Model:** Champion `GradientBoostingClassifier` calibrated at decision cutoff $\tau = 0.30$.
   - **Explainability:** Fast TreeSHAP decomposes local log-odds contributions, isolating top positive drivers pushing risk upward.

2. **NLP Social Engineering Signal (Text Classifier):**
   - **Ingestion:** Accompanying payment remarks, transaction notes, or inbound coercive SMS/WhatsApp messages.
   - **Normalization:** Regular expression substitution replacing raw URLs with `<URL>`, telephone numbers with `<PHONE>`, and currency values with `<AMOUNT>`, neutralizing adversarial text variations.
   - **Model:** Multinomial Naive Bayes trained on 6,000 domain messages across 10 scam phenotypes.
   - **Forensic Rule Layer:** Evaluates 9 specific cybercrime tactic patterns (Fake KYC, Utility Cutoff, Lottery, Remote Access Trojans, Customer Care Impersonation, QR Traps).

### 2.2 Risk Fusion & Domain Override Matrix

The composite risk score is governed by the `RiskScoringService`:

$$\text{Composite Score} = 100 \times \left( 0.65 \times P_{\text{ML}}(\text{Fraud}) + 0.35 \times P_{\text{NLP}}(\text{Scam}) \right)$$

#### Deterministic Safety Overrides:
To prevent edge-case failures where statistical models produce ambiguous probabilities for clear-cut criminal techniques, two deterministic domain overrides immediately elevate the transaction to **🔴 HIGH RISK (Score $\ge 95.0$)**:
1. **The UPI Golden Rule Override:** Any message instructing the user to enter their PIN or share an OTP to receive money immediately forces $P(\text{Fraud}) \ge 0.95$.
2. **Remote Access Trojan Override:** Any mention of remote control software (`AnyDesk`, `TeamViewer`, `QuickSupport`) paired with payment activity forces $P(\text{Fraud}) \ge 0.95$.

---

## 3. Data Flow & Transaction Lifecycle

```text
  [ User Transaction Input ]
               │
               ▼
  [ Input Validation & Bounds Check ]  ── (Rejects <= 0 amounts, invalid VPA formats)
               │
       ┌───────┴───────┐
       ▼               ▼
 [ Tabular ML ]   [ NLP Text ]
  (GradientBoost)  (TF-IDF + MNB)
       │               │
       └───────┬───────┘
               ▼
    [ Risk Fusion Engine ]
               │
               ├── Override Triggered? ──► [ Force HIGH RISK (95.0+) ]
               │
               ▼
    [ TreeSHAP Local Decomposition ]
               │
               ▼
    [ Tri-Tier Pre-Payment Advisory Nudge ]
       ├── 🟢 SAFE: Standard transfer prompt
       ├── 🟡 SUSPICIOUS: 5-second cognitive cool-down + caution note
       └── 🔴 HIGH RISK: Definite warning against PIN entry + factor details
               │
               ▼
    [ User Simulated Decision ] ──► [ Cancel (Protected) | Confirm (Simulated) ]
               │
               ▼
    [ Persistent History & Live Monitoring Ingestion ]
               │
               ▼
    [ SQLite Investigation Case Ingestion (data/cases.db) ]
               │
               ├── Case Triage & Incident Lifecycle (Open -> Investigating -> Resolved)
               ├── Compliance Audit Dossier Export (PDF, CSV, TXT)
               └── AI Fraud Intelligence Assistant Natural-Language Explanations
```

---

## 4. State Management & Persistence Architecture

### 4.1 In-Memory Caching Hierarchy
- **`@st.cache_resource`:** Used for immutable, compute-heavy engine singletons:
  - `load_fraud_detector()`: In-memory Gradient Boosting model, ColumnTransformer, and TreeSHAP explainer.
  - `load_message_analyzer()`: Fitted TF-IDF vectorizer and Multinomial Naive Bayes model.
  - `get_monitoring_engine()`: Simulated transaction ingestion and alert triage engine.
  - `get_case_manager()`: SQLite database connection pool and investigation manager.
  - `get_assistant()`: Context retriever and response generator.
- **`@st.cache_data`:** Used for exploratory dataset loaders (`data/raw/upi_transactions.csv`), ensuring zero disk re-reads during dashboard navigation.

### 4.2 SQLite Persistence Schema (`data/cases.db`)
The database ensures permanent survival of security investigation cases across server reboots, container cycling, and UI refreshes.

```mermaid
erDiagram
    CASES ||--o{ CASE_TIMELINE : contains
    CASES ||--o{ CASE_NOTES : contains

    CASES {
        string case_id PK "CASE-YYYYMMDD-XXXX"
        string transaction_id UK "Unique transaction reference"
        string created_at "ISO-8601 Timestamp"
        string updated_at "ISO-8601 Timestamp"
        string status "Open | Under Investigation | Resolved | Closed"
        string priority "Critical | High | Medium | Low"
        string assigned_investigator "Analyst Name"
        string findings "Formal investigation conclusion"
        string resolution_timestamp "Timestamp of resolution"
        float transaction_amount "Payment amount in INR"
        string receiver_name "Beneficiary label"
        string receiver_upi_id "Virtual Payment Address"
        string transaction_type "P2P | P2M | COLLECT_REQUEST"
        float fraud_probability "Model probability [0.0 - 1.0]"
        string risk_category "HIGH RISK | SUSPICIOUS | LOW RISK"
        float risk_score "Composite score [0.0 - 100.0]"
        string detected_patterns "JSON serialized list"
        string model_explanation "JSON serialized list"
        string shap_attribution "JSON serialized dict"
        string raw_telemetry "JSON sanitized dict"
        string nlp_analysis "JSON serialized dict"
        string recommendations "JSON serialized list"
    }

    CASE_TIMELINE {
        int id PK "Auto-increment primary key"
        string case_id FK "References cases(case_id)"
        string timestamp "Event timestamp"
        string action_type "CREATED | STATUS_CHANGE | PRIORITY_CHANGE | NOTE_ADDED | FINDINGS_UPDATED"
        string actor "Investigator or System"
        string description "Audit log entry"
        string metadata "JSON details"
    }

    CASE_NOTES {
        int id PK "Auto-increment primary key"
        string case_id FK "References cases(case_id)"
        string timestamp "Note timestamp"
        string author "Analyst username"
        string note_text "Forensic remark"
    }
```

---

## 5. Security Boundaries & Zero-Credential Protocols

1. **Zero Credential Exposure:**
   - The application **never** collects, processes, prompts for, or persists real banking PINs, MPINs, debit card numbers, CVVs, net banking credentials, or One-Time Passwords (OTPs).
   - In simulated flows, the confirmation action is strictly simulated (`SIMULATED_AUTH_SUCCESS`) without requesting authentication secrets.
2. **Recursive Telemetry Sanitization:**
   - Any transaction payload passed into persistence or reporting is processed through `sanitize_payload()`, recursively scrubbing keys matching `pin`, `mpin`, `otp`, `password`, `cvv`, `card_number`, `token`, or `secret`.
3. **Prompt Guardian Safeguard:**
   - The AI Fraud Assistant implements regex boundary inspection (`\b(pin|mpin|otp|password|cvv)\b`). Any query inquiring about sharing credentials immediately fires a defensive warning reminding the user of the Golden Rule of UPI.
4. **SQL Injection Prevention:**
   - All SQLite queries in `src/services/case_database.py` use parameterized SQL statements (`?` placeholders) with strict type coercions.
5. **Safe File Handling:**
   - PDF, CSV, and text reports are synthesized entirely in-memory using `io.BytesIO` and `io.StringIO` buffers, eliminating temporary file leaks on host disk storage.

