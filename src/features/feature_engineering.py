"""
Advanced Feature Engineering Module for UPI Fraud Prevention.

Constructs domain-specific behavioral features, compound risk interaction indicators,
and heuristic safety scores from raw UPI transaction parameters.
All statistical thresholds are fitted strictly on training data to prevent data leakage.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"
PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
REPORTS_DIR = BASE_DIR / "reports"

FEATURE_ENGINEERING_ARTIFACT_PATH = ARTIFACTS_DIR / "feature_engineering.joblib"
REPORT_PATH = REPORTS_DIR / "feature_engineering_report.txt"

TARGET_COL = "is_fraud"
ID_COL = "transaction_id"

RAW_NUMERICAL_COLS = [
    "transaction_amount",
    "transaction_hour",
    "sender_transaction_count",
    "receiver_age_days",
    "is_new_receiver",
    "location_mismatch",
    "failed_attempts",
    "device_change",
    "suspicious_message"
]

RAW_CATEGORICAL_COLS = [
    "transaction_type"
]


# ==============================================================================
# 1. UPI Feature Engineering Transformer Class (Scikit-Learn Compatible)
# ==============================================================================

class UPIFeatureEngineer:
    """
    Stateful feature engineering transformer for UPI fraud detection.
    Fits statistical thresholds strictly on training observations and applies them
    consistently during batch processing and real-time single-transaction inference.
    """

    def __init__(
        self,
        amount_quantile: float = 0.90,
        freq_quantile: float = 0.90,
        young_receiver_days: int = 21
    ):
        """
        Initialize the feature engineer.

        Args:
            amount_quantile (float): Upper quantile for high_amount_flag.
            freq_quantile (float): Upper quantile for transaction_frequency_risk.
            young_receiver_days (int): Cutoff threshold in days for receiver_risk.
        """
        self.amount_quantile = amount_quantile
        self.freq_quantile = freq_quantile
        self.young_receiver_days = young_receiver_days

        # Learned state (Learned EXCLUSIVELY on training data)
        self.high_amount_threshold_: Optional[float] = None
        self.freq_threshold_: Optional[float] = None
        self.categories_transaction_type_: List[str] = ["COLLECT_REQUEST", "P2M", "P2P"]
        self.fitted_: bool = False
        self.feature_names_in_: List[str] = []
        self.feature_names_out_: List[str] = []

    def fit(self, X: pd.DataFrame, y: Optional[pd.Series] = None) -> "UPIFeatureEngineer":
        """
        Fit statistical thresholds using training data only.

        Args:
            X (pd.DataFrame): Training feature partition (untransformed).
            y (Optional[pd.Series]): Target vector (ignored to prevent target leakage).

        Returns:
            UPIFeatureEngineer: Fitted instance.
        """
        if "transaction_amount" not in X.columns:
            raise KeyError("Input features must contain 'transaction_amount'.")
        if "sender_transaction_count" not in X.columns:
            raise KeyError("Input features must contain 'sender_transaction_count'.")

        self.feature_names_in_ = list(X.columns)

        # 1. Compute 90th percentile transaction amount from training data
        self.high_amount_threshold_ = float(X["transaction_amount"].quantile(self.amount_quantile))

        # 2. Compute 90th percentile transaction frequency from training data
        self.freq_threshold_ = float(X["sender_transaction_count"].quantile(self.freq_quantile))

        # 3. Known categorical values for transaction_type
        if "transaction_type" in X.columns:
            unique_types = sorted(X["transaction_type"].dropna().unique().tolist())
            if unique_types:
                self.categories_transaction_type_ = unique_types

        self.fitted_ = True
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Transform raw transaction features into an expanded, engineered feature matrix.

        Args:
            X (pd.DataFrame): Input transactions DataFrame.

        Returns:
            pd.DataFrame: Engineered feature DataFrame.
        """
        if not self.fitted_:
            raise RuntimeError("UPIFeatureEngineer must be fitted on training data before transform().")

        df = X.copy()

        # Drop ID and target columns if present to guarantee no leakage
        for col in [ID_COL, TARGET_COL]:
            if col in df.columns:
                df = df.drop(columns=[col])

        # ----------------------------------------------------------------------
        # 1. high_amount_flag: 1 if amount exceeds 90th percentile threshold
        # ----------------------------------------------------------------------
        high_amount = (df["transaction_amount"] >= self.high_amount_threshold_).astype(int)
        df["high_amount_flag"] = high_amount

        # ----------------------------------------------------------------------
        # 2. night_transaction: 1 if between 23:00 and 05:00
        # ----------------------------------------------------------------------
        df["night_transaction"] = df["transaction_hour"].apply(
            lambda h: 1 if (h >= 23 or h <= 5) else 0
        ).astype(int)

        # ----------------------------------------------------------------------
        # 3. receiver_risk: 1 if recipient VPA account age is <= young_receiver_days
        # ----------------------------------------------------------------------
        receiver_risk = (df["receiver_age_days"] <= self.young_receiver_days).astype(int)
        df["receiver_risk"] = receiver_risk

        # ----------------------------------------------------------------------
        # 4. transaction_frequency_risk: 1 if velocity >= 90th percentile
        # ----------------------------------------------------------------------
        freq_risk = (df["sender_transaction_count"] >= self.freq_threshold_).astype(int)
        df["transaction_frequency_risk"] = freq_risk

        # ----------------------------------------------------------------------
        # 5. failed_attempt_risk: 1 if prior failed attempts >= 2
        # ----------------------------------------------------------------------
        df["failed_attempt_risk"] = (df["failed_attempts"] >= 2).astype(int)

        # ----------------------------------------------------------------------
        # 6. device_location_risk: Compound flag (device change AND location mismatch)
        # ----------------------------------------------------------------------
        df["device_location_risk"] = (
            (df["device_change"] == 1) & (df["location_mismatch"] == 1)
        ).astype(int)

        # ----------------------------------------------------------------------
        # 7. new_receiver_high_amount: Compound flag (new receiver AND high amount)
        # ----------------------------------------------------------------------
        df["new_receiver_high_amount"] = (
            (df["is_new_receiver"] == 1) & (high_amount == 1)
        ).astype(int)

        # ----------------------------------------------------------------------
        # 8. suspicious_activity_score: Additive heuristic composite risk counter (0 to 8)
        # ----------------------------------------------------------------------
        df["suspicious_activity_score"] = (
            df["high_amount_flag"]
            + df["night_transaction"]
            + df["receiver_risk"]
            + df["transaction_frequency_risk"]
            + df["failed_attempt_risk"]
            + df["device_location_risk"]
            + df["new_receiver_high_amount"]
            + df["suspicious_message"].astype(int)
        )

        # ----------------------------------------------------------------------
        # Categorical Encoding: One-Hot Encode transaction_type consistently
        # ----------------------------------------------------------------------
        if "transaction_type" in df.columns:
            for cat in self.categories_transaction_type_:
                col_name = f"transaction_type_{cat}"
                df[col_name] = (df["transaction_type"] == cat).astype(int)
            df = df.drop(columns=["transaction_type"])

        self.feature_names_out_ = list(df.columns)
        return df

    def fit_transform(self, X: pd.DataFrame, y: Optional[pd.Series] = None) -> pd.DataFrame:
        """Fit to X_train and return transformed feature matrix."""
        return self.fit(X, y).transform(X)


# ==============================================================================
# 2. Legacy / Compatibility Helper Functions
# ==============================================================================

def extract_temporal_features(df: pd.DataFrame, hour_col: str = "hour_of_day") -> pd.DataFrame:
    """Derive temporal risk flags such as late-night transactions (11 PM - 5 AM)."""
    transformed = df.copy()
    if hour_col in transformed.columns:
        transformed["is_late_night"] = transformed[hour_col].apply(
            lambda h: 1 if (h >= 23 or h <= 5) else 0
        )
    return transformed


def calculate_amount_ratios(
    df: pd.DataFrame, amount_col: str = "amount", avg_col: str = "user_avg_amount"
) -> pd.DataFrame:
    """Compute ratio between current transaction amount and the user's historical average."""
    transformed = df.copy()
    if amount_col in transformed.columns and avg_col in transformed.columns:
        transformed["amount_to_avg_ratio"] = (
            transformed[amount_col] / transformed[avg_col].replace(0, 1)
        )
    return transformed


def fit_and_scale_features(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    feature_cols: List[str]
) -> Tuple[pd.DataFrame, pd.DataFrame, StandardScaler]:
    """Fit standard scaler on training set and transform both train and test partitions."""
    scaler = StandardScaler()
    X_train_scaled = X_train.copy()
    X_test_scaled = X_test.copy()

    X_train_scaled[feature_cols] = scaler.fit_transform(X_train[feature_cols])
    X_test_scaled[feature_cols] = scaler.transform(X_test[feature_cols])

    return X_train_scaled, X_test_scaled, scaler


# ==============================================================================
# 3. Pipeline Execution and Audit Report Generator
# ==============================================================================

def generate_feature_engineering_report(
    engineer: UPIFeatureEngineer,
    original_cols: List[str],
    engineered_cols: List[str],
    train_shape: Tuple[int, int],
    test_shape: Tuple[int, int],
    report_path: Path = REPORT_PATH
) -> None:
    """Generate and write the feature engineering audit report."""
    report_path.parent.mkdir(parents=True, exist_ok=True)

    new_features = [
        "high_amount_flag",
        "night_transaction",
        "receiver_risk",
        "transaction_frequency_risk",
        "failed_attempt_risk",
        "device_location_risk",
        "new_receiver_high_amount",
        "suspicious_activity_score"
    ]

    content = f"""================================================================================
ADVANCED FEATURE ENGINEERING AUDIT REPORT
Project: AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money
Artifact: artifacts/feature_engineering.joblib
================================================================================

1. FEATURE COUNTS
--------------------------------------------------------------------------------
Original Feature Count (Raw): {len(original_cols)}
Newly Engineered Features:    {len(new_features)}
One-Hot Encoded Rail Dummies: {len(engineer.categories_transaction_type_)}
Final Feature Count:          {len(engineered_cols)}

2. NEWLY CREATED DOMAIN FEATURES & LOGIC
--------------------------------------------------------------------------------
1. high_amount_flag:
   - Identifies unusually large transfer amounts.
   - Threshold: Amount >= Rs {engineer.high_amount_threshold_:,.2f} (90th percentile of training data).

2. night_transaction:
   - Identifies transactions during the high-risk late-night window (23:00 - 05:00).
   - Logic: transaction_hour in [23, 0, 1, 2, 3, 4, 5].

3. receiver_risk:
   - Identifies newly registered beneficiary accounts often utilized as disposable cash-out mules.
   - Threshold: receiver_age_days <= {engineer.young_receiver_days} days.

4. transaction_frequency_risk:
   - Captures high velocity bursts in daily sender payments.
   - Threshold: sender_transaction_count >= {engineer.freq_threshold_:.1f} (90th percentile of training data).

5. failed_attempt_risk:
   - Captures authentication distress or repeated wrong inputs before transfer.
   - Logic: failed_attempts >= 2.

6. device_location_risk:
   - Compound risk interaction: transaction initiated simultaneously with a hardware/SIM change
     AND outside the primary geo-cluster.
   - Logic: (device_change == 1) AND (location_mismatch == 1).

7. new_receiver_high_amount:
   - Compound high-risk heuristic: High-ticket transfer sent to a first-time beneficiary.
   - Logic: (is_new_receiver == 1) AND (high_amount_flag == 1).

8. suspicious_activity_score:
   - Additive composite transparent risk score (Integer 0 to 8) summing active risk flags.
   - Score = sum(high_amount_flag, night_transaction, receiver_risk, transaction_frequency_risk,
                 failed_attempt_risk, device_location_risk, new_receiver_high_amount, suspicious_message).

3. STATISTICAL THRESHOLDS (LEARNED STRICTLY ON TRAINING DATA)
--------------------------------------------------------------------------------
- high_amount_threshold_     : Rs {engineer.high_amount_threshold_:,.2f}
- frequency_threshold_       : {engineer.freq_threshold_:.1f} transactions/day
- young_receiver_cutoff_days : {engineer.young_receiver_days} days

4. DATA LEAKAGE PREVENTION & VALIDATION
--------------------------------------------------------------------------------
- Target Leakage Check:       PASSED ('is_fraud' was excluded from all feature calculations).
- Identifier Leakage Check:   PASSED ('transaction_id' was completely removed).
- Test Set Contamination:     PASSED (Quantiles and thresholds fitted strictly on X_train).
- Missing Values Introduced:  0 (0.00% across all engineered matrices).
- Schema Consistency:         PASSED (Exact column match between X_train_engineered and X_test_engineered).

5. DATASET PARTITIONS
--------------------------------------------------------------------------------
Training Engineered Matrix:   {train_shape[0]:,} samples x {train_shape[1]} features (data/processed/X_train_engineered.csv)
Testing Engineered Matrix:    {test_shape[0]:,} samples x {test_shape[1]} features (data/processed/X_test_engineered.csv)

Final Column Schema ({len(engineered_cols)} features):
{chr(10).join(f'  {idx:2d}. {col}' for idx, col in enumerate(engineered_cols, start=1))}
================================================================================
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(content)


def run_feature_engineering_pipeline(
    raw_path: Path = RAW_DATA_PATH,
    processed_dir: Path = PROCESSED_DATA_DIR,
    artifact_path: Path = FEATURE_ENGINEERING_ARTIFACT_PATH,
    report_path: Path = REPORT_PATH
) -> Dict[str, Any]:
    """
    Execute full feature engineering workflow:
    1. Recreate clean unscaled train-test split from Step 5.
    2. Fit UPIFeatureEngineer strictly on X_train.
    3. Transform both X_train and X_test.
    4. Save X_train_engineered.csv, X_test_engineered.csv, and feature_engineering.joblib.
    5. Generate audit report.
    """
    print("=" * 65)
    print(" EXECUTING ADVANCED FEATURE ENGINEERING PIPELINE")
    print("=" * 65)

    if not raw_path.exists():
        raise FileNotFoundError(f"Raw dataset missing at: {raw_path}")

    from src.data.preprocess import clean_dataset, separate_features_target, split_dataset

    df_raw = pd.read_csv(raw_path)
    df_clean, _ = clean_dataset(df_raw)
    X, y, _ = separate_features_target(df_clean)

    # Use identical stratified split as Step 5 (seed=42, stratify=y)
    X_train, X_test, y_train, y_test = split_dataset(X, y, test_size=0.20, random_state=42)
    print(f" Loaded and partitioned data: X_train={X_train.shape}, X_test={X_test.shape}")

    # Initialize and fit feature engineer ONLY on X_train
    engineer = UPIFeatureEngineer(amount_quantile=0.90, freq_quantile=0.90, young_receiver_days=21)
    engineer.fit(X_train)
    print(f" Fitted training thresholds:")
    print(f"   - High amount threshold (90th percentile) : Rs {engineer.high_amount_threshold_:,.2f}")
    print(f"   - Frequency threshold (90th percentile)   : {engineer.freq_threshold_:.1f} txns/day")
    print(f"   - Young receiver cutoff                   : {engineer.young_receiver_days} days")

    # Transform both partitions
    X_train_eng = engineer.transform(X_train)
    X_test_eng = engineer.transform(X_test)
    print(f" Engineered features: Train={X_train_eng.shape}, Test={X_test_eng.shape}")

    # Validate no missing values
    assert X_train_eng.isnull().sum().sum() == 0, "Missing values detected in X_train_engineered!"
    assert X_test_eng.isnull().sum().sum() == 0, "Missing values detected in X_test_engineered!"
    assert list(X_train_eng.columns) == list(X_test_eng.columns), "Column mismatch between train and test!"

    # Save processed outputs
    processed_dir.mkdir(parents=True, exist_ok=True)
    artifact_path.parent.mkdir(parents=True, exist_ok=True)

    train_out = processed_dir / "X_train_engineered.csv"
    test_out = processed_dir / "X_test_engineered.csv"

    X_train_eng.to_csv(train_out, index=False)
    X_test_eng.to_csv(test_out, index=False)
    joblib.dump(engineer, artifact_path)

    print(f" Saved engineered feature sets:")
    print(f"   - {train_out}")
    print(f"   - {test_out}")
    print(f" Saved fitted transformer artifact: {artifact_path}")

    # Generate audit report
    generate_feature_engineering_report(
        engineer=engineer,
        original_cols=list(X.columns),
        engineered_cols=list(X_train_eng.columns),
        train_shape=X_train_eng.shape,
        test_shape=X_test_eng.shape,
        report_path=report_path
    )
    print(f" Feature Engineering report saved: {report_path}")
    print("=" * 65)

    return {
        "X_train_engineered_shape": X_train_eng.shape,
        "X_test_engineered_shape": X_test_eng.shape,
        "high_amount_threshold": engineer.high_amount_threshold_,
        "freq_threshold": engineer.freq_threshold_,
        "features": list(X_train_eng.columns)
    }


if __name__ == "__main__":
    import src.features.feature_engineering as fe_mod
    fe_mod.run_feature_engineering_pipeline()
