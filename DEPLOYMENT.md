# Deployment & Containerization Guide: AI-Powered UPI Fraud Detection System

This guide provides complete instructions for containerizing, testing, and deploying the **AI-Powered UPI Fraud Detection System** across local container runtimes and major cloud hosting platforms.

---

## 1. System Architecture & Container Topology

```
                  +----------------------------------------------+
                  |               Public Internet                |
                  +----------------------------------------------+
                                         |
                                         v (Port 8501 / $PORT)
                  +----------------------------------------------+
                  |          Reverse Proxy / TLS Ingress         |
                  +----------------------------------------------+
                                         |
                                         v
+------------------------------------------------------------------------------+
| Container: upi-fraud-shield (Python 3.13-slim, Non-Root User: appuser)       |
|                                                                              |
|  +------------------------------------------------------------------------+  |
|  | Streamlit UI Server (app.py)                                           |  |
|  |   - 14 Interactive Views & Dashboards                                  |  |
|  |   - Health Endpoint: /_stcore/health                                   |  |
|  +------------------------------------------------------------------------+  |
|                                    |                                         |
|                                    v                                         |
|  +------------------------------------------------------------------------+  |
|  | Core ML Inference & Analytics Engines (Self-Contained & Offline-Ready) |  |
|  |   - UPIFraudDetector (XGBoost / Gradient Boosting / Random Forest)     |  |
|  |   - MessageAnalyzer (TF-IDF + Calibrated Naive Bayes + Heuristics)     |  |
|  |   - TreeSHAP & Explainer Engine                                        |  |
|  |   - FraudIntelligenceEngine & Graph Analyzer                           |  |
|  +------------------------------------------------------------------------+  |
|          |                                                  |                |
|          v                                                  v                |
|  +-----------------------+                         +----------------------+  |
|  | Model Artifacts       |                         | healthcheck.py Probe |  |
|  | (/app/artifacts)      |                         | (Runtime Diagnostic) |  |
|  +-----------------------+                         +----------------------+  |
+------------------------------------------------------------------------------+
                                         |
                                         v (Read/Write Mount)
                  +----------------------------------------------+
                  |   Persistent Volume Mount: /app/data         |
                  |     - SQLite Investigation Database: cases.db|
                  |     - Case Timelines, Notes, Audit Records   |
                  +----------------------------------------------+
```

---

## 2. Docker Setup & Configuration Files

The project contains a production-hardened containerization setup:

- **`Dockerfile`**: Builds a multi-layer, Python 3.13-slim container with pre-built binary wheels, a non-root system user (`appuser`, UID 1000), internal health checks, and optimized layer caching.
- **`docker-compose.yml`**: Automates container startup, local port forwarding (`8501:8501`), resource limits (2 CPU / 2GB RAM), and persistent volume mounting (`upi_fraud_shield_data` -> `/app/data`).
- **`.dockerignore`**: Excludes temporary files, git history, virtual environments, caches, and test artifacts to maintain a lightweight image.
- **`healthcheck.py`**: Standalone diagnostic script verifying Python dependencies, model artifacts, SQLite database read/write permissions, and HTTP service readiness.
- **`.env.example`**: Documents all server and storage environment variables with zero exposed secrets.

---

## 3. Local Docker Build & Run Instructions

### Prerequisites
- Docker Engine / Docker Desktop (v20.10+ or v24+)
- Docker Compose (v2.0+)

### A. Using Docker Compose (Recommended)

1. **Clone or navigate to the project directory:**
   ```powershell
   cd "C:\Users\Purushottam\OneDrive\Desktop\scam"
   ```

2. **Copy environment variables template:**
   ```powershell
   Copy-Item .env.example .env
   ```

3. **Build and start the container in detached mode:**
   ```powershell
   docker compose up -d --build
   ```

4. **Verify container health and status:**
   ```powershell
   docker compose ps
   ```

5. **View live application logs:**
   ```powershell
   docker compose logs -f upi-fraud-shield
   ```

6. **Access the application:**
   Open your browser at [http://localhost:8501](http://localhost:8501)

7. **Stop the container:**
   ```powershell
   docker compose down
   ```
   *(Note: The volume `upi_fraud_shield_data` is preserved, retaining all investigation cases).*

---

### B. Using Docker CLI Directly

1. **Build the Docker image:**
   ```powershell
   docker build -t upi-fraud-shield:latest .
   ```

2. **Run container with persistent volume mounting:**
   ```powershell
   docker run -d `
     --name upi-fraud-shield `
     -p 8501:8501 `
     -v upi_cases_data:/app/data `
     --restart unless-stopped `
     upi-fraud-shield:latest
   ```

3. **Inspect container health:**
   ```powershell
   docker inspect --format='{{json .State.Health}}' upi-fraud-shield
   ```

4. **Run internal container healthcheck manually:**
   ```powershell
   docker exec -it upi-fraud-shield python healthcheck.py --strict-http
   ```

5. **Stop and remove container:**
   ```powershell
   docker stop upi-fraud-shield
   docker rm upi-fraud-shield
   ```

---

## 4. Container Health Check Verification

The system includes a dedicated healthcheck probe in `healthcheck.py`. It runs every 30 seconds inside Docker:

```dockerfile
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD python healthcheck.py --strict-http || exit 1
```

### Probing Layers:
1. **Python Environment**: Verifies Python 3.13 and presence of `numpy`, `pandas`, `sklearn`, `joblib`, `streamlit`.
2. **Model Artifacts**: Verifies that `best_model.joblib`, `message_model.joblib`, `model_metadata.json`, and `feature_engineering.joblib` exist, are non-empty, and load cleanly.
3. **Database Health**: Verifies SQLite connectivity to `cases.db`, table schemas, and write lock acquisition.
4. **Streamlit HTTP Endpoint**: Probes `http://127.0.0.1:8501/_stcore/health` for an `HTTP 200 OK` response.

---

## 5. Data Persistence Strategy

| Data Component | Location | Storage Type | Persistence Strategy |
| :--- | :--- | :--- | :--- |
| **Investigation Database** | `/app/data/cases.db` | Persistent SQLite | **Must be mounted to a persistent volume** (`upi_cases_data` or host `./data`). Survives restarts, redeployments, and updates. |
| **Model Artifacts** | `/app/artifacts/` | Read-Only Files | Baked directly into the Docker image. Zero runtime download required. |
| **Baseline Raw Datasets** | `/app/data/raw/` | Read-Only CSV | Baked into the Docker image for EDA charts and graph analysis. |
| **Session State & UI** | In-Memory (Streamlit) | Transient | Resets on browser refresh or session termination. |

> [!IMPORTANT]
> **Ephemeral Filesystem Warning**: If deploying on platforms without persistent disks (e.g. free Streamlit Community Cloud), changes to `cases.db` will persist only for the container's current lifetime. For production persistence, use a host volume, a cloud persistent disk (Render/Railway), or attach a managed cloud database.

---

## 6. Cloud Hosting Comparison & Selection Matrix

| Provider | Persistent SQLite Storage | Compute (Free/Low-Cost) | Custom Dockerfile | Ease of Setup | Recommendation |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Railway** | **Yes** (Mountable Volume at `/app/data`, \$0.25/GB/mo) | 0.5-8 vCPU, 512MB-8GB RAM (Usage-based) | **Yes** (Auto-detects `Dockerfile`) | Easy (Git push) | **Recommended for Full Persistence & Production** |
| **Render** | **Yes** (Persistent Disk on Paid plans: \$7/mo + \$1/GB) | 0.5 CPU, 512MB RAM (Free tier spins down after 15m) | **Yes** (Native Docker service) | Easy (Git push) | **Recommended for Docker Web Services** |
| **Streamlit Community Cloud** | **No** (Ephemeral container storage; wipes on restart) | 1 GB RAM, Shared vCPU (Free) | No (Direct Git repository runner) | Easiest (1-Click) | **Recommended for Quick Free Demos / Showcases** |
| **Hugging Face Spaces** | **Add-on** (Persistent Storage \$5/mo; default is ephemeral) | 2 vCPU, 16 GB RAM (Generous Free tier) | **Yes** (Docker Space) | Moderate (Git/Space setup) | **Recommended for High-Memory ML Demos** |

---

## 7. Step-by-Step Cloud Deployment Guides

### Option A: Railway (Production Choice with Persistent Volume)

Railway provides seamless Docker deployment with native persistent volume support.

1. **Push your code to a GitHub repository**:
   ```powershell
   git add .
   git commit -m "feat: dockerize upi fraud shield application"
   git push origin main
   ```
2. **Create a New Project on Railway**:
   - Log in to [Railway.app](https://railway.app).
   - Click **"New Project"** -> **"Deploy from GitHub repo"** -> Select your repository.
3. **Add a Persistent Volume**:
   - In the Railway dashboard, select your service.
   - Go to the **Volumes** tab -> Click **"Add Volume"**.
   - Set the mount path to: `/app/data`.
4. **Configure Environment Variables**:
   - `PORT`: Railway assigns this automatically.
   - `UPI_DB_PATH`: `/app/data/cases.db`.
   - `STREAMLIT_SERVER_PORT`: `${{PORT}}`.
   - `STREAMLIT_SERVER_HEADLESS`: `true`.
5. **Set Healthcheck Path**:
   - In service settings, set Healthcheck Path to: `/_stcore/health`.
6. **Deploy**:
   - Railway will build the `Dockerfile`, mount `/app/data`, and provide a public HTTPS URL (e.g. `https://upi-fraud-shield.up.railway.app`).

---

### Option B: Streamlit Community Cloud (Quickest Free Demo)

Ideal for showcasing without Docker overhead.

1. **Push repository to GitHub**:
   Ensure `requirements.txt`, `app.py`, `config.py`, `src/`, `artifacts/`, and `data/` are committed.
2. **Open Streamlit Community Cloud**:
   - Visit [share.streamlit.io](https://share.streamlit.io).
   - Click **"New app"**.
3. **Configure Deployment**:
   - Repository: `your-username/upi-fraud-shield`
   - Branch: `main`
   - Main file path: `app.py`
4. **Advanced Settings (Python Version)**:
   - Select **Python 3.13** (or 3.12).
5. **Deploy**:
   - Click **"Deploy!"**.
   - Streamlit Cloud will install `requirements.txt` and launch the app in ~2 minutes.
   - *Note: In Streamlit Cloud, investigation cases are stored in local SQLite during the session, but will reset if the app is restarted by Streamlit.*

---

### Option C: Render (Docker Web Service)

1. Log in to [Render.com](https://render.com).
2. Click **"New +"** -> **"Web Service"**.
3. Connect your GitHub repository.
4. Set Environment to: **Docker**.
5. Configure Settings:
   - Name: `upi-fraud-shield`
   - Region: Select closest region (e.g. Singapore or Frankfurt)
   - Branch: `main`
   - Health Check Path: `/_stcore/health`
6. (Optional) For persistent data, attach a Render Disk mounted to `/app/data`.
7. Click **"Create Web Service"**.

---

### Option D: Hugging Face Spaces (Docker SDK)

1. Create a new Space at [huggingface.co/spaces](https://huggingface.co/spaces).
2. Space SDK: Select **Docker** (Blank template).
3. Clone the Space repo locally or push from your git remote:
   ```bash
   git remote add space https://huggingface.co/spaces/YOUR_USERNAME/upi-fraud-shield
   git push space main
   ```
4. HF Spaces automatically builds the `Dockerfile` and serves it on port 8501.

---

## 8. Deployment Security & Hardening Checklist

- [x] **Non-Root Execution**: Container runs strictly under `appuser` (UID 1000, GID 1000).
- [x] **Zero Stored Secrets**: Application operates 100% offline. No API keys, passwords, or tokens hardcoded in git.
- [x] **No UPI PIN / Password Persistence**: Sanitization layer prevents sensitive credentials from ever being written to `cases.db`.
- [x] **Safe `.dockerignore`**: Excludes IDE folders, caches, credentials, and git logs from image layers.
- [x] **Minimal Attack Surface**: Uses `python:3.13-slim` base with minimal packages; apt caches purged.
- [x] **Strict Port Binding**: Exposes only necessary web port (8501).

---

## 9. Troubleshooting & Diagnostics

### Common Issues & Solutions

#### 1. Port 8501 Already in Use
**Symptom**: `Bind for 0.0.0.0:8501 failed: port is already allocated`.
**Resolution**:
```powershell
# Change host port mapping in docker-compose.yml or CLI:
docker run -p 8502:8501 upi-fraud-shield:latest
```

#### 2. SQLite Database Permission Denied
**Symptom**: `sqlite3.OperationalError: unable to open database file`.
**Resolution**:
The container runs as non-root `appuser` (UID 1000). Ensure the mounted host volume has appropriate permissions:
```bash
# On Linux hosts:
sudo chown -R 1000:1000 ./data
chmod -R 775 ./data
```

#### 3. Container Fails Health Check on Startup
**Symptom**: Container status remains `unhealthy` after 20-30 seconds.
**Resolution**:
Check detailed health logs:
```powershell
docker inspect --format='{{range .State.Health.Log}}{{.Output}}{{end}}' upi-fraud-shield
```
Or execute manual probe inside the container:
```powershell
docker exec -it upi-fraud-shield python healthcheck.py
```

---

## 10. Local Host Verification Notice

> [!NOTE]
> **Host Environment Status**: During the preparation of this release on the current Windows developer workstation, Docker Desktop CLI was not detected in the system environment PATH.
>
> **Verification Completed**:
> - All Docker configuration files (`Dockerfile`, `docker-compose.yml`, `.dockerignore`, `.env.example`) have been authored according to Docker standards and linted for syntax validity.
> - The diagnostic script `healthcheck.py` was executed directly under Python 3.13.9, confirming that all 4 model artifacts, SQLite database schemas, write operations, and Python dependencies pass with **Exit Code 0 (HEALTHY)**.
> - All 181 comprehensive automated unit, integration, and security tests pass cleanly (`pytest tests/`).
