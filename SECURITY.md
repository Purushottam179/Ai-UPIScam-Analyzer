# Security Policy: AI-Powered UPI Fraud Detection System

We take the security and integrity of the **AI-Powered UPI Fraud Detection System** seriously. This policy outlines our security practices, supported versions, and responsible disclosure procedures.

---

## 🔒 1. Supported Versions

Security updates and patches are actively provided for the following releases:

| Version | Supported | Notes |
| :--- | :--- | :--- |
| **1.0.x** | **Yes** | Current Production & Competition Release (Python 3.13) |
| < 1.0.0 | No | Legacy prototype iterations |

---

## 🛡️ 2. Core Security Invariants

The architecture enforces five fundamental security mandates:

### A. Strict Zero-Credential Guarantee
- The application **never** collects, requests, processes, stores, or logs authentic banking PINs, 4- or 6-digit MPINs, netbanking passwords, CVVs, or OTPs.
- In simulated payment flows, mock PIN inputs are explicitly masked, labeled for demonstration only, and never transmitted over external networks or persisted to databases.

### B. Recursive Telemetry Sanitization
- All telemetry payloads written to the local SQLite database (`data/cases.db`) or exported via case management pass through `sanitize_payload()`.
- Prohibited credential keys (`mpin`, `pin`, `otp`, `password`, `cvv`, `auth_token`, `secret_key`) are recursively stripped or redacted before persistence.

### C. Defensive Prompt Guardian
- The AI Fraud Assistant monitors inbound user queries for credential-theft patterns (`\b(pin|mpin|otp|password|cvv)\b`).
- When detected, the engine raises an immediate security alert emphasizing the **Golden Rule of UPI: Entering a PIN is only required to SEND money, never to receive.**

### D. Parameterized Database Queries
- All database operations in `CaseDatabase` utilize strictly parameterized SQL statements (`?` placeholders). Dynamic string concatenation in SQL queries is prohibited.

### E. Container Hardening & Non-Root Execution
- The production Docker container executes under a dedicated unprivileged user (`appuser`, UID 1000, GID 1000).
- Root privileges and system administrative capabilities are dropped inside the running container.

---

## 🚨 3. Reporting a Vulnerability

If you discover a potential security vulnerability, weakness, or credential leak, please report it responsibly:

1. **Do NOT open a public GitHub issue.**
2. Send an email describing the vulnerability with steps to reproduce to the repository maintainers or security contacts.
3. Include:
   - Description of the vulnerability.
   - Component or file affected (e.g. `src/services/case_database.py`).
   - Proof of concept or reproduction steps.
   - Potential impact.
4. Maintainers will review the report and provide an initial response within 48 hours.
5. If verified, a patch will be prepared and released before public advisory disclosure.
