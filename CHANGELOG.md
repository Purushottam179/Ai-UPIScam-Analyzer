# Changelog: AI-Powered UPI Fraud Detection System

All notable changes to this project are documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-11-17

### Added
- **Production Containerization**: Multi-layer, hardened `Dockerfile` based on `python:3.13-slim` running as non-root `appuser` (UID 1000).
- **Docker Compose Orchestration**: `docker-compose.yml` supporting persistent volume mounting (`upi_fraud_shield_data` -> `/app/data`) for the SQLite investigation database.
- **Automated Healthcheck Diagnostics**: `healthcheck.py` probe verifying Python runtime, 4 core model artifacts, SQLite database read/write permissions, and Streamlit HTTP health status (`/_stcore/health`).
- **Comprehensive Deployment Guide**: `DEPLOYMENT.md` providing architectural diagrams, platform matrices, and step-by-step guides for Railway, Streamlit Cloud, Render, and Hugging Face Spaces.
- **Fintech Cybersecurity UI/UX**: Commercial dark theme interface (`#0A1128` navy base, `#00E5FF` cyan accents, `#0052FF` primary accents), 14 unified navigation views, metric KPI cards, and interactive Plotly figures.
- **AI Fraud Intelligence Assistant**: Conversational cybersecurity advisor powered by natural-language Q&A, context retrieval, and defensive prompt injection guardrails.
- **SOC Fraud Investigation Center**: Incident case management suite backed by SQLite persistence (`cases.db`), audit timeline logs, investigator notes, and downloadable PDF forensic reports.
- **Live Fraud Monitoring Console**: Simulated SOC event monitor featuring live transaction telemetry streams, pause/resume controls, and risk distribution analysis.
- **Fraud Intelligence & Pattern Engine**: Suspicious pattern detector and NetworkX graph visualizer mapping interconnected mule VPAs and velocity drains.
- **Scam Scenario Simulator**: Interactive educational module covering 10 real-world Indian UPI fraud categories (Electricity Bill, Fake KYC, Inbound Collect, Remote App, etc.).
- **Dual-Signal Analytical Fusion**: Synthesizes behavioral telemetry (Gradient Boosting) with NLP social engineering analysis (TF-IDF + Calibrated Naive Bayes).
- **Explainable AI (TreeSHAP)**: Global and local Shapley value feature attributions, waterfall plots, and plain-English risk driver interpretations.
- **Automated Test Suite**: 190 automated unit, integration, edge-case, security, and deployment tests across 18 test files with 100% pass rate.
- **CI/CD Pipeline**: GitHub Actions workflow (`.github/workflows/tests.yml`) executing Ruff linting, dependency caching, healthcheck probes, and pytest suites on Python 3.13.

### Security
- Enforced strict **Zero-Credential Guarantee**: Recursive sanitization scrubbing all PINs, passwords, and CVVs before serialization.
- Parameterized all SQLite queries preventing SQL injection vulnerabilities.
- Audited workspace confirming zero hardcoded credentials or API tokens.
