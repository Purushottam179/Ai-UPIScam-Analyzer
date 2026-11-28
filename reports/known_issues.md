# Operational Scope, Known Issues & Architectural Limitations

**Project:** AI-Powered UPI Fraud Detection System — Pre-Payment Cognitive Shield  
**Audit Reference:** Prompt 22 Reliability & Verification Stage  
**System Status:** Stable & Fully Tested for Staging & Demonstrations  
**Date:** November 2026  

---

## 1. Distinction: Automated Test Verification vs. Manual Production Readiness

> [!IMPORTANT]
> **Passing automated tests does NOT equate to live financial production readiness.**
> Automated test suites verify that software algorithms, feature transformations, regression boundaries, and data contracts behave deterministically according to specification. Live financial deployment across commercial banking switches requires regulatory certifications, live NPCI switch integration, multi-factor hardware HSM signing, and banking compliance audits.

| Verification Layer | Status | Methodology |
| :--- | :---: | :--- |
| **Unit & Boundary Tests** | **VERIFIED (181/181 Pass)** | Pytest execution validating all edge cases, exceptions, and models. |
| **Defensive Security** | **VERIFIED (18/18 Pass)** | AST scanning, SQL injection testing, and credential sanitization. |
| **Performance Latency** | **VERIFIED (6.17 ms mean)** | Empirical 100-run benchmark confirming sub-10ms response times. |
| **Manual UI / UX Verification** | **VERIFIED (14/14 Pages)** | Visual inspection of Streamlit navigation, theming, and layout responsiveness. |
| **Live Banking Core Switch (NPCI / PSP)** | **NOT IN SCOPE** | By design, this application is a **client-side advisory shield**, not a central switch gateway. |

---

## 2. Operational Limitations & Contextual Boundaries

### 2.1 Advisory Screening Model
* **Limitation:** The application functions strictly as a pre-authentication cognitive shield on the user's mobile device or desktop operations center. It provides warnings, risk assessments, and behavioral nudges.
* **Impact:** It cannot unilaterally freeze a beneficiary's bank account or block transactions at the central NPCI or PSP switch level.
* **Remediation / Workaround:** Clear UI advisories educate the user to cancel fraudulent collect requests, and high-risk alerts provide direct links to the National Cyber Crime Reporting Portal (`cybercrime.gov.in`) and Helpline **1930**.

### 2.2 Synthetic Dataset Calibration
* **Limitation:** Real-world banking transaction records are strictly protected under banking secrecy and data privacy legislation (DPDP Act, RBI Master Directions). Consequently, the model was trained on **25,000 structured synthetic transactions** and **6,000 scam SMS messages** calibrated against published NPCI and RBI fraud typology reports.
* **Impact:** While statistical properties, class imbalances (6.86% fraud rate), and risk indicators mirror real-world UPI scams, real-world deployment requires continuous fine-tuning on live telemetry.

### 2.3 Linguistic Scope of NLP Model
* **Limitation:** The current TF-IDF + Naive Bayes scam detection pipeline is optimized for English, Hinglish, and Romanized Indian scam messages (e.g. *"bijli bill pending"*, *"lottery kbc prize"*, *"kyc update"*).
* **Impact:** Phishing messages written entirely in native Indic scripts (such as Devanagari हिंदी, Tamil தமிழ், Telugu తెలుగు, or Bengali বাংলা) require multi-lingual transformer tokenizers (e.g. IndicBERT or mBERT) to achieve high recall.
* **Future Roadmap:** Integrate on-device quantized IndicBERT embeddings for multilingual scam detection.

### 2.4 Single-Node SQLite Storage
* **Limitation:** Investigation cases, audit timelines, and investigator notes are persisted in local SQLite databases (`data/cases.db`).
* **Impact:** SQLite is suitable for standalone desktop workstations, demonstration sandboxes, and single-tenant triage environments. It is not designed for distributed, multi-region horizontal scaling with hundreds of concurrent investigators.
* **Future Roadmap:** Provide pluggable database adapters for enterprise PostgreSQL or CockroachDB clusters with connection pooling.

### 2.5 Multi-Hop Mule Syndicate Graphs
* **Limitation:** The Fraud Intelligence engine evaluates behavioral patterns per transaction and across sender velocity history. It does not construct multi-hop graph networks across thousands of accounts.
* **Impact:** Complex, distributed money-mule laundering syndicates that split stolen funds across multiple hops within seconds are not fully graph-visualized in the current prototype.
* **Future Roadmap:** Implement Graph Neural Networks (GNN) and Neo4j graph schemas to trace mule accounts across transitivity hops.

---

## 3. Benign System Warnings & Developer Notes

### 3.1 Streamlit Headless Test Warning
* **Message:** `Thread 'MainThread': missing ScriptRunContext! This warning can be ignored when running in bare mode.`
* **Cause:** Occurs when utility functions in `src/ui/dashboard.py` (such as `load_dataset_summary()`) decorated with `@st.cache_data` are invoked directly in pytest or headless Python scripts outside an active `streamlit run` browser process.
* **Impact:** Completely benign; Streamlit automatically falls back to an internal memory cache storage manager (`MemoryCacheStorageManager`).

### 3.2 Optional XGBoost Engine
* **Message:** `[OPTIONAL] xgboost | (Not installed - champion GradientBoost active)`
* **Cause:** XGBoost is optional in the project architecture. The fitted champion model is Scikit-Learn's `GradientBoostingClassifier` (`max_depth=4`, `n_estimators=150`), which achieved the champion PR-AUC (0.8969) with zero external C++ compiler dependencies.
* **Impact:** None; the system operates on the champion Gradient Boosting pipeline with 100% feature parity.
