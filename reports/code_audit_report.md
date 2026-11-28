# Codebase Audit and Architectural Integrity Report

**Project:** AI-Powered UPI Fraud Detection System — Pre-Payment Cognitive Shield  
**Evaluation Environment:** Python 3.13.9 (Windows x64), Streamlit 1.51.0, Scikit-Learn 1.7.2  
**Audit Date:** November 2026  
**Auditor:** Autonomous Systems & QA Team  

---

## 1. Executive Summary

A comprehensive static and dynamic codebase audit was conducted across all **71 Python source files**, application configuration files, model artifacts, and test suites. The objective of this audit was to identify syntax anomalies, unhandled exceptions, import errors, circular dependencies, path traversal vulnerabilities, interface inconsistencies, and resource management leaks prior to real-world demonstration and staging deployment.

### Key Audit Highlights:
* **Total Python Files Audited:** 71 files across `src/`, `tests/`, `scripts/`, and root entry points.
* **Syntax Status:** 100% clean compilation (`py_compile`). Two Python 3.12+ `SyntaxWarning` invalid escape sequences were identified and resolved.
* **Circular Dependencies:** 0 circular imports detected.
* **Component Decoupling:** Business logic and machine learning pipelines are decoupled from Streamlit UI rendering, facilitating full headless automated testing.
* **Resource Cleanup:** In-memory SQLite connections updated with explicit `.close()` and `__del__()` destructor hooks, eliminating dangling connection warnings.

---

## 2. Findings by Severity & Remediation

| ID | Module / File | Category | Severity | Issue Description | Remediation Applied |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **AUD-01** | `src/services/response_generator.py:160` | Syntax | **Medium** | Python 3.12+ `SyntaxWarning: invalid escape sequence '\g'` in normal string (`$\ge 2$`). In future Python versions, this elevates to a fatal `SyntaxError`. | Converted `$\ge 2$` to clean Unicode string `≥ 2`. |
| **AUD-02** | `src/ui/about_page.py:114` | Syntax | **Medium** | Python 3.12+ `SyntaxWarning: invalid escape sequence '\p'` in triple-quoted string (`$\phi_i(x)$`). | Converted docstring to raw triple-quoted string (`r"""..."""`). |
| **AUD-03** | `src/services/case_manager.py` | Interface | **Medium** | Lack of a direct parameter-based convenience constructor for investigation case instantiation (`create_case_from_transaction`). | Added `create_case_from_transaction(...)` with input validation for transaction amount, receiver name, and VPA formatting. |
| **AUD-04** | `src/services/case_database.py` | Resource | **Low** | Temporary in-memory SQLite instances (`:memory:`) retained open file handles during quick-succession unit tests, triggering `ResourceWarning`. | Implemented `.close()` and `__del__()` destructor methods on `CaseDatabase` to safely terminate shared connections. |
| **AUD-05** | `src/services/investigation_report.py` | Encoding | **Medium** | FPDF standard fonts threw `UnicodeEncodeError` when rendering the Indian Rupee symbol (`₹`) or accented characters. | Implemented `clean_pdf_text()` pre-sanitizer mapping `₹` to `Rs.` and encoding cleanly via `latin-1` replacement. |
| **AUD-06** | `requirements-dev.txt` | Config | **Low** | Missing centralized development dependencies declaration for security and coverage tools. | Authored `requirements-dev.txt` documenting `pytest`, `pytest-cov`, `coverage`, `bandit`, `ruff`, and `flake8`. |
| **AUD-07** | `src/data/generate_dataset.py`, `src/ui/scenario_page.py` | Code Hygiene | **Informational** | Dead/unused type imports (`typing.List`, `typing.Dict`) flagged by Ruff. | Documented in audit register; imports do not affect runtime performance. |

---

## 3. Structural & Architectural Audit

### 3.1 Directory Topology & Module Decoupling
```
├── artifacts/             # Trained GradientBoost & TF-IDF artifacts + metadata JSON
├── assets/                # Commercial dark-navy CSS design tokens and responsive queries
├── data/
│   ├── raw/               # 25,000 transaction CSV + 6,000 scam message CSV
│   └── processed/         # Engineered train/test feature matrices
├── reports/               # Formal compliance dossiers, benchmark results, figures
├── scripts/               # Benchmarking automation scripts
├── src/
│   ├── analysis/          # Exploratory data analysis routines
│   ├── data/              # Ingestion, validation, and schema checking
│   ├── explainability/    # TreeSHAP explainer with marginal fallback
│   ├── features/          # UPIFeatureEngineer fitted transformers
│   ├── models/            # Model training and evaluation suites
│   ├── services/          # Core headless business logic & database services
│   └── ui/                # Streamlit presentation views and reusable widgets
└── tests/                 # 19 Pytest test suites (181 test cases)
```

### 3.2 Dependency Verification
All 13 core packages were audited for Python 3.13 binary compatibility on Windows x64:
* `streamlit` (v1.51.0), `pandas` (v2.3.3), `numpy` (v2.3.5), `scikit-learn` (v1.7.2)
* `plotly` (v6.3.0), `shap` (v0.54.1), `joblib` (v1.5.2), `nltk` (v3.9.2)
* `imbalanced-learn` (v0.14.0), `fpdf2` (v2.9.0), `matplotlib` (v3.10.6), `seaborn` (v0.13.2)
* **Zero C++ Compiler Dependency:** No C++ Build Tools or Visual Studio dependencies are required for deployment.

---

## 4. Exception Handling & Resilience Architecture

The codebase enforces layered exception handling across all external interfaces:

1. **Model Missing Fallback:** If `best_model.joblib` or `message_model.joblib` cannot be located, `UPIFraudDetector` raises explicit `FileNotFoundError` with human-actionable remediation instructions. `MessageAnalyzer` implements an automated fallback to its heuristic rule-based engine, ensuring zero-downtime text threat scanning.
2. **XAI Fallback:** If `shap` native C-extensions are missing or raise memory errors, `UPIExplainer` automatically catches the exception and falls back to model-agnostic marginal feature perturbation attribution.
3. **Database Transaction Safety:** All SQLite database writes in `CaseDatabase` utilize Python context managers with automatic rollback on exception and index enforcement.
4. **Input Boundaries:** Input validators reject non-numeric values, negative or zero transaction amounts, invalid payment channels, and malformed VPAs with explicit `ValueError` exceptions.

---

## 5. Audit Conclusion

The codebase demonstrates high architectural cohesion, clean separation of concerns, robust boundary handling, and complete resilience under Python 3.13. All identified syntax warnings and connection leak issues have been remedied. The system is structurally verified for staging and operational demonstrations.
