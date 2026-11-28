# Final Execution & Operational Guide: AI-Powered UPI Fraud Shield

This guide provides exact commands and operating procedures to set up, test, train, and launch the **AI-Powered UPI Fraud Detection System**.

---

## 1. System Requirements & Runtime Environment

- **Python Runtime:** Python 3.13 (`3.13.9` verified; compatible with Python >= 3.10)
- **Operating Systems:** Windows 10/11, Ubuntu 22.04+, macOS 13+
- **Hardware Requirements:**
  - CPU: Dual-core x86_64 or ARM64 (Minimum 2.0 GHz)
  - RAM: 2 GB minimum (4 GB recommended)
  - Storage: 200 MB free disk space
- **C++ Compiler:** **None required**. All packages provide pre-built binary wheels.

---

## 2. Environment Setup (Step-by-Step)

### Windows PowerShell:
```powershell
# 1. Clone or navigate to the project directory
cd "C:\Users\Purushottam\OneDrive\Desktop\scam"

# 2. Create Python 3.13 virtual environment
py -3.13 -m venv .venv

# 3. Activate the virtual environment
.\.venv\Scripts\Activate.ps1
# (If execution policy blocks activation: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process)

# 4. Upgrade pip and install production & development dependencies
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements-dev.txt

# 5. Run runtime diagnostics probe
python healthcheck.py --preflight
```

### Linux / macOS (Bash):
```bash
# 1. Navigate to directory
cd scam

# 2. Create virtual environment
python3.13 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt

# 4. Run preflight diagnostics
python healthcheck.py --preflight
```

---

## 3. Application Execution

### Launch the Complete 14-Page Streamlit Dashboard:
```powershell
streamlit run app.py
```
Or with explicit Python launcher:
```powershell
py -3.13 -m streamlit run app.py
```

The application will start and open automatically in your browser at:
`http://localhost:8501`

---

## 4. Docker Container Execution

### Using Docker Compose (Recommended):
```powershell
# 1. Copy environment template
Copy-Item .env.example .env

# 2. Build and launch container in detached mode with persistent volume
docker compose up -d --build

# 3. Check container health status
docker compose ps

# 4. View real-time container logs
docker compose logs -f upi-fraud-shield

# 5. Access application at: http://localhost:8501
```

### Using Direct Docker CLI:
```powershell
# Build image
docker build -t upi-fraud-shield:latest .

# Run container with persistent data volume
docker run -d `
  -p 8501:8501 `
  -v upi_cases_data:/app/data `
  --name upi-fraud-shield `
  --restart unless-stopped `
  upi-fraud-shield:latest
```

---

## 5. Automated Testing & Verification Commands

### Run Full Pytest Regression Suite (190 Tests):
```powershell
py -3.13 -m pytest tests/ -v
```

### Run Pytest Coverage Analysis:
```powershell
py -3.13 -m pytest --cov=src --cov-report=term tests/
```

### Run 14-Step User Journey Verification:
```powershell
python scripts/test_user_journey.py
```

### Run Static Security Scan (Bandit):
```powershell
python -m bandit -r src -ll
```

### Run Code Quality & Linting (Ruff):
```powershell
python -m ruff check src tests
```

---

## 6. End-to-End Model Retraining Pipeline (Optional)

All pre-trained champion models are already included in `artifacts/models/`. If you wish to retrain all models from scratch:

```powershell
# 1. Regenerate synthetic baseline telemetry & messages
python -m src.data.generate_dataset
python -m src.data.generate_messages

# 2. Run preprocessing & stratification
python -m src.data.preprocess

# 3. Run feature engineering pipeline
python -m src.features.feature_engineering

# 4. Train tabular ML models (Gradient Boosting, Random Forest, etc.)
python -m src.models.train

# 5. Train NLP Scam Classifier
python -m src.models.train_message_model

# 6. Evaluate models on holdout test set & update metrics
python -m src.models.evaluate

# 7. Confirm system health
python healthcheck.py --preflight
```

---

## 7. Troubleshooting Common Operational Issues

### Issue 1: Port 8501 is already in use
**Symptom:** `Port 8501 is already in use, using another port.`
**Resolution:**
```powershell
# Run Streamlit on a different port:
streamlit run app.py --server.port=8502
```

### Issue 2: PowerShell blocks `.venv` script activation
**Symptom:** `.\.venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled on this system.`
**Resolution:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
```

### Issue 3: Missing SQLite Cases Database in Container
**Symptom:** `sqlite3.OperationalError: unable to open database file`
**Resolution:**
The container runs under non-root user `appuser` (UID 1000). Ensure the mounted persistent volume or host folder `/app/data` is writable by UID 1000:
```bash
sudo chown -R 1000:1000 ./data
```

### Issue 4: TreeSHAP binary extension fallback
**Symptom:** `SHAP C-extension not available, using marginal perturbation fallback.`
**Resolution:**
No action required. The system includes an automated, zero-compiler fallback that approximates feature attributions using marginal perturbation deltas with 100% uptime.
