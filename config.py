"""
System Configuration and Constants for AI-Powered UPI Fraud Detection.

This module centralizes filesystem paths, feature definitions, model hyperparameters,
risk tier thresholds, and scam detection heuristics.
"""

import os
from pathlib import Path

# ==============================================================================
# 1. Base Paths & Directory Setup
# ==============================================================================
BASE_DIR = Path(os.environ.get("UPI_BASE_DIR", Path(__file__).resolve().parent))

DATA_DIR = Path(os.environ.get("UPI_DATA_DIR", BASE_DIR / "data"))
DATA_RAW_DIR = DATA_DIR / "raw"
DATA_PROCESSED_DIR = DATA_DIR / "processed"

ARTIFACTS_DIR = Path(os.environ.get("UPI_ARTIFACTS_DIR", BASE_DIR / "artifacts"))
REPORTS_DIR = Path(os.environ.get("UPI_REPORTS_DIR", BASE_DIR / "reports"))
ASSETS_DIR = Path(os.environ.get("UPI_ASSETS_DIR", BASE_DIR / "assets"))
TESTS_DIR = BASE_DIR / "tests"

# Server, Runtime & Cloud Deployment Configuration
PORT = int(os.environ.get("PORT", os.environ.get("STREAMLIT_SERVER_PORT", 8501)))
STREAMLIT_SERVER_HEADLESS = os.environ.get("STREAMLIT_SERVER_HEADLESS", "true").lower() in ("true", "1", "yes")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
DATABASE_PATH = Path(os.environ.get("UPI_DB_PATH", DATA_DIR / "cases.db"))

# Ensure runtime directories exist
for directory in [DATA_RAW_DIR, DATA_PROCESSED_DIR, ARTIFACTS_DIR, REPORTS_DIR, ASSETS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# ==============================================================================
# 2. Artifact Paths
# ==============================================================================
TABULAR_SCALER_PATH = ARTIFACTS_DIR / "tabular_scaler.joblib"
TFIDF_VECTORIZER_PATH = ARTIFACTS_DIR / "tfidf_vectorizer.joblib"
LOGISTIC_REGRESSION_PATH = ARTIFACTS_DIR / "baseline_lr.joblib"
RANDOM_FOREST_PATH = ARTIFACTS_DIR / "random_forest.joblib"
XGBOOST_PATH = ARTIFACTS_DIR / "xgboost_champion.joblib"
NLP_MODEL_PATH = ARTIFACTS_DIR / "nlp_scam_classifier.joblib"
METRICS_SUMMARY_PATH = ARTIFACTS_DIR / "metrics_summary.json"

# ==============================================================================
# 3. Model Hyperparameters & Training Setup
# ==============================================================================
RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5

# Risk Score Thresholds (0.0 to 1.0)
RISK_THRESHOLD_SAFE = 0.35
RISK_THRESHOLD_HIGH = 0.70

# Hybrid Score Fusion Weights
WEIGHT_TABULAR_MODEL = 0.60
WEIGHT_NLP_MESSAGE = 0.40

# ==============================================================================
# 4. Feature Definitions
# ==============================================================================
NUMERICAL_FEATURES = [
    "amount",
    "amount_to_avg_ratio",
    "hour_of_day",
    "tx_frequency_7d",
    "recipient_age_days",
    "is_new_recipient",
    "is_late_night",
    "is_collect_request",
    "daily_tx_count"
]

CATEGORICAL_FEATURES = [
    "tx_type",           # 'P2P', 'P2M', 'COLLECT_REQUEST'
    "device_fingerprint" # 'KNOWN_PRIMARY', 'NEW_DEVICE'
]

TARGET_COLUMN = "is_fraud"

# ==============================================================================
# 5. NLP Scam Keywords & Critical Red-Flag Patterns
# ==============================================================================
SCAM_KEYWORDS = [
    "electricity bill",
    "lottery prize",
    "kyc suspended",
    "kyc expired",
    "cashback reward",
    "claim bonus",
    "enter pin to receive",
    "part-time job",
    "urgent refund",
    "account blocked",
    "customs clearance",
    "courier pending",
    "bank manager verification"
]

