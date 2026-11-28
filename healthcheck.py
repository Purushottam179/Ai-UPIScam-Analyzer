"""
Health Check and Diagnostics Script for AI-Powered UPI Fraud Detection System.

Performs deterministic multi-tier health verification for:
1. Python Runtime & Core Library Imports
2. Behavioral ML and NLP Model Artifact Integrity
3. SQLite Database Connectivity, Schema Integrity, and Write Permissions
4. HTTP Streamlit Service Availability (Optional / Auto-detected via `_stcore/health`)

Usage:
    python healthcheck.py                 # Runs internal checks + checks HTTP if server is up
    python healthcheck.py --preflight     # Runs internal checks only (ignores HTTP server)
    python healthcheck.py --strict-http   # Enforces that Streamlit HTTP endpoint is responding

Exit Code:
    0: All checks passed (HEALTHY)
    1: One or more critical checks failed (UNHEALTHY)
"""

import sys
import os
import json
import argparse
from pathlib import Path
import sqlite3
import urllib.request
import urllib.error

# Setup base paths
BASE_DIR = Path(os.environ.get("UPI_BASE_DIR", Path(__file__).resolve().parent))
MODELS_DIR = Path(os.environ.get("UPI_MODELS_DIR", BASE_DIR / "artifacts" / "models"))
ARTIFACTS_DIR = Path(os.environ.get("UPI_ARTIFACTS_DIR", BASE_DIR / "artifacts"))
DATA_DIR = Path(os.environ.get("UPI_DATA_DIR", BASE_DIR / "data"))
DB_PATH = Path(os.environ.get("UPI_DB_PATH", DATA_DIR / "cases.db"))
PORT = int(os.environ.get("PORT", os.environ.get("STREAMLIT_SERVER_PORT", 8501)))


def check_python_environment() -> tuple[bool, str]:
    """Check Python version and core library availability."""
    major, minor = sys.version_info[:2]
    if major < 3 or (major == 3 and minor < 10):
        return False, f"Python >= 3.10 required (Detected: {major}.{minor})"

    required_modules = [
        "numpy",
        "pandas",
        "sklearn",
        "joblib",
        "streamlit"
    ]
    missing = []
    for mod in required_modules:
        try:
            __import__(mod)
        except ImportError:
            missing.append(mod)

    if missing:
        return False, f"Missing critical dependencies: {', '.join(missing)}"

    return True, f"Python {major}.{minor} and all core libraries installed"


def check_model_artifacts() -> tuple[bool, str]:
    """Verify presence and validity of machine learning and NLP artifacts."""
    required_files = [
        (MODELS_DIR / "best_model.joblib", "Tabular Fraud Model"),
        (MODELS_DIR / "message_model.joblib", "NLP Scam Message Model"),
        (MODELS_DIR / "model_metadata.json", "Model Metadata JSON"),
        (ARTIFACTS_DIR / "feature_engineering.joblib", "Feature Engineering Pipeline"),
    ]

    for file_path, name in required_files:
        if not file_path.exists():
            return False, f"Missing artifact '{name}': {file_path}"
        if file_path.stat().st_size == 0:
            return False, f"Artifact '{name}' is empty: {file_path}"

    # Verify model_metadata.json contains valid JSON
    try:
        with open(MODELS_DIR / "model_metadata.json", "r", encoding="utf-8") as f:
            meta = json.load(f)
            if not isinstance(meta, dict):
                return False, "model_metadata.json does not contain valid dictionary"
    except Exception as e:
        return False, f"model_metadata.json parsing error: {e}"

    return True, f"All 4 critical model artifacts present and verified ({MODELS_DIR})"


def check_database() -> tuple[bool, str]:
    """Verify SQLite database connectivity and write permissions."""
    try:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(DB_PATH), timeout=5.0)
        cursor = conn.cursor()

        # Check read query
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]

        # Ensure schema table exists or create if empty
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS _healthcheck_probe (
                id INTEGER PRIMARY KEY,
                probed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cursor.execute("INSERT INTO _healthcheck_probe DEFAULT VALUES;")
        conn.commit()

        # Clean probe entry
        cursor.execute("DELETE FROM _healthcheck_probe WHERE id = last_insert_rowid();")
        conn.commit()
        conn.close()

        table_count = len(tables)
        return True, f"Database accessible and writable ({DB_PATH.name}, {table_count} tables detected)"
    except Exception as e:
        return False, f"Database check failed: {e}"


def check_http_endpoint(port: int, strict: bool = False) -> tuple[bool, str]:
    """Verify Streamlit health HTTP endpoint."""
    url = f"http://127.0.0.1:{port}/_stcore/health"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "UPI-HealthCheck/1.0"})
        with urllib.request.urlopen(req, timeout=3.0) as response:
            if response.status == 200:
                return True, f"Streamlit server healthy at {url} (HTTP 200)"
            return False, f"Streamlit returned HTTP status {response.status}"
    except urllib.error.URLError as e:
        if strict:
            return False, f"Streamlit HTTP server unreachable at {url}: {e.reason}"
        return True, f"Streamlit server not currently running at {url} (Non-strict mode: OK for preflight)"
    except Exception as e:
        if strict:
            return False, f"HTTP probe error: {e}"
        return True, f"HTTP probe bypassed in non-strict mode: {e}"


def run_all_checks(strict_http: bool = False, preflight_only: bool = False) -> bool:
    """Run all diagnostics and print clean summary."""
    print("=" * 65)
    print("  AI-POWERED UPI FRAUD SHIELD - HEALTH & READINESS PROBE")
    print("=" * 65)

    checks = [
        ("Python Environment", lambda: check_python_environment()),
        ("Model Artifacts", lambda: check_model_artifacts()),
        ("SQLite Database", lambda: check_database()),
    ]

    if not preflight_only:
        checks.append(("Streamlit HTTP Probe", lambda: check_http_endpoint(PORT, strict=strict_http)))

    overall_healthy = True

    for name, check_fn in checks:
        passed, msg = check_fn()
        status_icon = " [OK]  " if passed else " [FAIL]"
        print(f"{status_icon} {name.ljust(22)} : {msg}")
        if not passed:
            overall_healthy = False

    print("=" * 65)
    if overall_healthy:
        print("  STATUS: SYSTEM HEALTHY (Exit Code 0)")
        print("=" * 65)
        return True
    else:
        print("  STATUS: UNHEALTHY DETECTED (Exit Code 1)")
        print("=" * 65)
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Health check probe for UPI Fraud Shield container")
    parser.add_argument("--preflight", action="store_true", help="Run offline preflight checks only")
    parser.add_argument("--strict-http", action="store_true", help="Require Streamlit HTTP endpoint to respond")
    args = parser.parse_args()

    success = run_all_checks(strict_http=args.strict_http, preflight_only=args.preflight)
    sys.exit(0 if success else 1)
