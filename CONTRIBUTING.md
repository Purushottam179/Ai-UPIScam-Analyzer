# Contributing to AI-Powered UPI Fraud Shield

Thank you for your interest in contributing to **UPI Fraud Shield**! Our goal is to provide an accessible, pre-transaction cognitive defense system to protect consumers from financial scams before money is irreversibly transferred.

---

## 📋 Code of Conduct & Contribution Standards

By contributing to this project, you agree to uphold our ethical standards:
1. **Zero-Credential Guarantee**: Never introduce code, forms, logs, or databases that capture, store, or transmit genuine banking credentials, 4- or 6-digit MPINs, passwords, CVVs, or OTPs.
2. **Synthetic Data Policy**: Do not commit real banking telemetry, genuine victim communications, or personal identifiable information (PII). All training and demonstration records must remain strictly synthetic.
3. **Reproducibility & Open Source**: Ensure models, feature transformers, and pipelines remain fully reproducible using free, open-source tooling.

---

## 🛠️ Local Development Setup

### 1. Prerequisites
- **Python 3.13** (or Python >= 3.10)
- **Git**
- *(Optional)* Docker Engine & Docker Compose

### 2. Setting Up the Environment

```powershell
# 1. Clone the repository
git clone https://github.com/<YOUR_USERNAME>/<YOUR_REPOSITORY>.git
cd <YOUR_REPOSITORY>

# 2. Create and activate a virtual environment
python -m venv .venv
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate

# 3. Install core and development dependencies
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt

# 4. Run preflight diagnostics
python healthcheck.py --preflight
```

---

## 🧪 Development Workflow & Quality Gates

Before opening a Pull Request, verify that your changes satisfy all quality gates:

### 1. Code Quality & Linting
Run Ruff to check formatting and syntax across source code and test files:
```powershell
ruff check src tests
```

### 2. Automated Test Suite
Run the full pytest suite. All tests must pass:
```powershell
pytest tests/ -v
```

### 3. Application Verification
Verify that the Streamlit application starts and renders cleanly:
```powershell
streamlit run app.py
```

---

## 🔄 Submitting a Pull Request

1. **Branch Naming**:
   - `feature/description` for new capabilities or algorithms
   - `fix/issue-description` for bug fixes
   - `docs/description` for documentation improvements
2. **Commit Guidelines**:
   - Write clear, concise commit messages in the imperative mood (e.g. `feat: add graph cycle detection for mule VPAs`).
   - Do not bundle unrelated changes into a single commit.
3. **Pull Request Checklist**:
   - [ ] Branch is rebased against the latest `main`.
   - [ ] All 190 tests pass (`pytest tests/`).
   - [ ] Ruff checks pass (`ruff check src tests`).
   - [ ] Preflight healthcheck passes (`python healthcheck.py --preflight`).
   - [ ] Documentation updated if relevant.
