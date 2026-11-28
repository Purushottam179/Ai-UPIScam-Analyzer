"""
Data Cleaning, Preprocessing, and Transformation Pipeline.

Transforms raw UPI transactions into a clean, normalized, model-ready dataset
using Scikit-learn ColumnTransformer and Pipeline. Strict train-test separation
prevents data leakage.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# Default Project Paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"
PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
REPORTS_DIR = BASE_DIR / "reports"
PREPROCESSOR_ARTIFACT_PATH = ARTIFACTS_DIR / "preprocessor.joblib"
REPORT_PATH = REPORTS_DIR / "preprocessing_report.txt"

# Feature Schema Definitions
ID_COLUMN = "transaction_id"
TARGET_COLUMN = "is_fraud"

CATEGORICAL_COLUMNS = [
    "transaction_type"
]

NUMERICAL_COLUMNS = [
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


def load_and_inspect_data(file_path: Path = RAW_DATA_PATH) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Load raw CSV data and compute baseline inspection metrics.

    Args:
        file_path (Path): Path to the raw transactions CSV.

    Returns:
        Tuple[pd.DataFrame, Dict[str, Any]]: Loaded DataFrame and inspection summary.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Raw data file not found at: {file_path}")

    df = pd.read_csv(file_path)
    inspection_info = {
        "original_rows": len(df),
        "original_cols": len(df.columns),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": df.isnull().sum().to_dict(),
        "total_missing": int(df.isnull().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "categorical_uniques": {
            col: df[col].unique().tolist() for col in CATEGORICAL_COLUMNS if col in df.columns
        },
        "target_distribution": df[TARGET_COLUMN].value_counts().to_dict() if TARGET_COLUMN in df.columns else {}
    }
    return df, inspection_info


def clean_dataset(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Clean the dataset by removing duplicates and validating numerical/categorical ranges.

    Args:
        df (pd.DataFrame): Raw transactions DataFrame.

    Returns:
        Tuple[pd.DataFrame, Dict[str, Any]]: Sanitized DataFrame and cleaning audit statistics.
    """
    initial_count = len(df)
    cleaned_df = df.copy()

    # 1. Deduplicate records
    cleaned_df = cleaned_df.drop_duplicates()
    duplicates_removed = initial_count - len(cleaned_df)

    # 2. Validate transaction amounts (must be strictly positive)
    if "transaction_amount" in cleaned_df.columns:
        invalid_amounts = (cleaned_df["transaction_amount"] <= 0).sum()
        cleaned_df = cleaned_df[cleaned_df["transaction_amount"] > 0]
    else:
        invalid_amounts = 0

    # 3. Validate hour range (0 to 23)
    if "transaction_hour" in cleaned_df.columns:
        invalid_hours = (~cleaned_df["transaction_hour"].between(0, 23)).sum()
        cleaned_df = cleaned_df[cleaned_df["transaction_hour"].between(0, 23)]
    else:
        invalid_hours = 0

    # 4. Validate target column (strictly binary {0, 1})
    if TARGET_COLUMN in cleaned_df.columns:
        invalid_targets = (~cleaned_df[TARGET_COLUMN].isin([0, 1])).sum()
        cleaned_df = cleaned_df[cleaned_df[TARGET_COLUMN].isin([0, 1])]
    else:
        invalid_targets = 0

    audit_stats = {
        "duplicates_removed": duplicates_removed,
        "invalid_amounts_removed": int(invalid_amounts),
        "invalid_hours_removed": int(invalid_hours),
        "invalid_targets_removed": int(invalid_targets),
        "cleaned_rows": len(cleaned_df)
    }

    return cleaned_df, audit_stats


def separate_features_target(
    df: pd.DataFrame,
    target_col: str = TARGET_COLUMN,
    id_col: str = ID_COLUMN
) -> Tuple[pd.DataFrame, pd.Series, pd.Series]:
    """
    Isolate input features X from target variable y and identifier column.
    Ensures transaction_id is completely excluded from X to prevent identity leakage.

    Args:
        df (pd.DataFrame): Cleaned transactions DataFrame.
        target_col (str): Target column name.
        id_col (str): Identifier column name.

    Returns:
        Tuple[pd.DataFrame, pd.Series, pd.Series]: (X_features, y_target, id_series)
    """
    if target_col not in df.columns:
        raise KeyError(f"Target column '{target_col}' not found in DataFrame.")

    y = df[target_col].astype(int)
    ids = df[id_col] if id_col in df.columns else pd.Series(index=df.index, dtype=str)

    drop_cols = [c for c in [target_col, id_col] if c in df.columns]
    X = df.drop(columns=drop_cols)

    return X, y, ids


def split_dataset(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.20,
    random_state: int = 42
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Perform stratified train-test split preserving minority class ratio.

    Args:
        X (pd.DataFrame): Input feature matrix.
        y (pd.Series): Binary target series.
        test_size (float): Proportion of samples for evaluation set.
        random_state (int): Random seed for reproducibility.

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]: X_train, X_test, y_train, y_test
    """
    return train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )


def build_preprocessor_pipeline(
    numerical_cols: List[str] = None,
    categorical_cols: List[str] = None
) -> ColumnTransformer:
    """
    Construct a Scikit-learn ColumnTransformer with robust imputers and scalers.

    Numerical Pipeline:
      1. SimpleImputer(strategy='median') -> Handles missing values
      2. StandardScaler() -> Scales continuous values to zero-mean unit-variance

    Categorical Pipeline:
      1. SimpleImputer(strategy='most_frequent') -> Handles missing categories
      2. OneHotEncoder(handle_unknown='ignore', sparse_output=False) -> Converts to binary dummies

    Args:
        numerical_cols (List[str], optional): Continuous/discrete feature names.
        categorical_cols (List[str], optional): Categorical feature names.

    Returns:
        ColumnTransformer: Assembled preprocessing pipeline.
    """
    num_cols = numerical_cols or NUMERICAL_COLUMNS
    cat_cols = categorical_cols or CATEGORICAL_COLUMNS

    num_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    cat_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False))
    ])

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", num_pipeline, num_cols),
            ("cat", cat_pipeline, cat_cols)
        ],
        remainder="drop"
    )

    return preprocessor


def fit_and_transform_data(
    preprocessor: ColumnTransformer,
    X_train: pd.DataFrame,
    X_test: pd.DataFrame
) -> Tuple[pd.DataFrame, pd.DataFrame, ColumnTransformer, List[str]]:
    """
    Fit preprocessor strictly on X_train, then transform both X_train and X_test.
    Prevents data leakage by ensuring zero knowledge of test set statistics during fitting.

    Args:
        preprocessor (ColumnTransformer): Initialized pipeline.
        X_train (pd.DataFrame): Training feature partition.
        X_test (pd.DataFrame): Testing feature partition.

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, ColumnTransformer, List[str]]:
            Transformed X_train, transformed X_test, fitted pipeline, and derived column names.
    """
    # 1. Fit ONLY on training partition
    preprocessor.fit(X_train)

    # 2. Transform both partitions
    X_train_arr = preprocessor.transform(X_train)
    X_test_arr = preprocessor.transform(X_test)

    # 3. Retrieve output feature names
    raw_feature_names = preprocessor.get_feature_names_out()
    # Clean prefixes (e.g., 'num__transaction_amount' -> 'transaction_amount')
    clean_feature_names = [
        name.replace("num__", "").replace("cat__", "") for name in raw_feature_names
    ]

    # 4. Wrap back into DataFrames
    X_train_df = pd.DataFrame(X_train_arr, columns=clean_feature_names, index=X_train.index)
    X_test_df = pd.DataFrame(X_test_arr, columns=clean_feature_names, index=X_test.index)

    return X_train_df, X_test_df, preprocessor, clean_feature_names


def save_processed_data(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    preprocessor: ColumnTransformer,
    output_dir: Path = PROCESSED_DATA_DIR,
    artifact_path: Path = PREPROCESSOR_ARTIFACT_PATH
) -> Dict[str, Path]:
    """
    Serialize processed feature matrices, target vectors, and preprocessor artifact.

    Args:
        X_train (pd.DataFrame): Processed train features.
        X_test (pd.DataFrame): Processed test features.
        y_train (pd.Series): Train target vector.
        y_test (pd.Series): Test target vector.
        preprocessor (ColumnTransformer): Fitted preprocessor.
        output_dir (Path): Destination directory for processed CSVs.
        artifact_path (Path): Destination path for preprocessor joblib artifact.

    Returns:
        Dict[str, Path]: Map of created file paths.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_path.parent.mkdir(parents=True, exist_ok=True)

    paths = {
        "X_train": output_dir / "X_train.csv",
        "X_test": output_dir / "X_test.csv",
        "y_train": output_dir / "y_train.csv",
        "y_test": output_dir / "y_test.csv",
        "preprocessor": artifact_path
    }

    X_train.to_csv(paths["X_train"], index=False)
    X_test.to_csv(paths["X_test"], index=False)
    y_train.to_frame(name=TARGET_COLUMN).to_csv(paths["y_train"], index=False)
    y_test.to_frame(name=TARGET_COLUMN).to_csv(paths["y_test"], index=False)

    joblib.dump(preprocessor, paths["preprocessor"])

    return paths


def generate_preprocessing_report(
    inspection: Dict[str, Any],
    cleaning: Dict[str, Any],
    train_counts: Dict[str, Any],
    test_counts: Dict[str, Any],
    output_features: List[str],
    report_path: Path = REPORT_PATH
) -> None:
    """
    Generate an audit report for dataset preprocessing and leakage prevention.

    Args:
        inspection (Dict[str, Any]): Initial inspection stats.
        cleaning (Dict[str, Any]): Cleaning and validation stats.
        train_counts (Dict[str, Any]): Training set distributions.
        test_counts (Dict[str, Any]): Test set distributions.
        output_features (List[str]): Final engineered feature names.
        report_path (Path): Destination text file path.
    """
    report_path.parent.mkdir(parents=True, exist_ok=True)

    train_total = train_counts["total"]
    train_fraud = train_counts["fraud"]
    train_pct = (train_fraud / train_total) * 100 if train_total > 0 else 0

    test_total = test_counts["total"]
    test_fraud = test_counts["fraud"]
    test_pct = (test_fraud / test_total) * 100 if test_total > 0 else 0

    content = f"""================================================================================
PREPROCESSING AND FEATURE ENGINEERING AUDIT REPORT
Project: AI-Powered UPI Fraud Detection
Artifact: artifacts/preprocessor.joblib
================================================================================

1. DATASET LIFECYCLE & CLEANING
--------------------------------------------------------------------------------
Original Dataset Records:     {inspection['original_rows']:,}
Original Column Count:        {inspection['original_cols']}
Duplicate Records Removed:    {cleaning['duplicates_removed']}
Invalid Values Handled:       {cleaning['invalid_amounts_removed'] + cleaning['invalid_hours_removed'] + cleaning['invalid_targets_removed']}
Missing Values Imputed:       {inspection['total_missing']}
Final Cleaned Records:        {cleaning['cleaned_rows']:,}

2. FEATURE SEPARATION & LEAKAGE SAFEGUARDS
--------------------------------------------------------------------------------
Identifier Column:            '{ID_COLUMN}' (Completely dropped from features X)
Target Label:                 '{TARGET_COLUMN}' (Isolated into y)
Data Leakage Prevention:      Preprocessor fitted STRICTLY on X_train.
                             X_test transformed using training distribution parameters.
Standardization:              Zero-mean unit-variance scaling on continuous features.
Encoding Strategy:            One-Hot Encoding with handle_unknown='ignore' on transaction_type.

3. FINAL ENGINEERED FEATURE SET ({len(output_features)} features)
--------------------------------------------------------------------------------
Numerical Features ({len(NUMERICAL_COLUMNS)}):
{chr(10).join(f'  - {c}' for c in NUMERICAL_COLUMNS)}

Categorical Features ({len(CATEGORICAL_COLUMNS)}):
{chr(10).join(f'  - {c}' for c in CATEGORICAL_COLUMNS)}

Encoded Output Columns ({len(output_features)}):
{chr(10).join(f'  {idx:2d}. {feat}' for idx, feat in enumerate(output_features, start=1))}

4. STRATIFIED PARTITION AUDIT (80% Train / 20% Test)
--------------------------------------------------------------------------------
TRAINING SET (X_train, y_train):
  - Total Samples:            {train_total:,} (80.00%)
  - Legitimate Transactions:  {train_counts['legit']:,} ({100 - train_pct:.2f}%)
  - Fraudulent Transactions:  {train_fraud:,} ({train_pct:.2f}%)

TESTING SET (X_test, y_test):
  - Total Samples:            {test_total:,} (20.00%)
  - Legitimate Transactions:  {test_counts['legit']:,} ({100 - test_pct:.2f}%)
  - Fraudulent Transactions:  {test_fraud:,} ({test_pct:.2f}%)

Stratification Variance:      {abs(train_pct - test_pct):.4f}% (Distribution perfectly preserved)

5. GENERATED ARTIFACTS
--------------------------------------------------------------------------------
- data/processed/X_train.csv
- data/processed/X_test.csv
- data/processed/y_train.csv
- data/processed/y_test.csv
- artifacts/preprocessor.joblib
================================================================================
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(content)


def run_preprocessing_pipeline() -> Dict[str, Any]:
    """
    Execute end-to-end data cleaning, preprocessing, and export pipeline.

    Returns:
        Dict[str, Any]: Execution summary.
    """
    print("=" * 65)
    print(" EXECUTING DATA CLEANING & PREPROCESSING PIPELINE")
    print("=" * 65)

    # 1. Load & Inspect
    df_raw, inspection = load_and_inspect_data()
    print(f" Loaded raw dataset: {inspection['original_rows']:,} rows, {inspection['original_cols']} cols.")

    # 2. Clean & Validate
    df_clean, cleaning = clean_dataset(df_raw)
    print(f" Cleaned dataset: {cleaning['cleaned_rows']:,} rows (Duplicates removed: {cleaning['duplicates_removed']}).")

    # 3. Separate Features and Target
    X, y, _ = separate_features_target(df_clean)
    print(f" Separated features X ({X.shape[1]} cols) and target y.")

    # 4. Stratified Split
    X_train, X_test, y_train, y_test = split_dataset(X, y, test_size=0.20, random_state=42)
    print(f" Split data: Train={len(X_train):,}, Test={len(X_test):,}")

    # 5. Build Preprocessor & Transform (Fit ONLY on train)
    preprocessor = build_preprocessor_pipeline()
    X_train_proc, X_test_proc, fitted_preprocessor, feature_names = fit_and_transform_data(
        preprocessor, X_train, X_test
    )
    print(f" Preprocessing complete: {len(feature_names)} engineered features.")

    # 6. Save Processed Datasets & Artifact
    paths = save_processed_data(
        X_train_proc, X_test_proc, y_train, y_test, fitted_preprocessor
    )
    print(f" Saved processed matrices to: {PROCESSED_DATA_DIR}")
    print(f" Saved fitted preprocessor artifact to: {PREPROCESSOR_ARTIFACT_PATH}")

    # 7. Audit Report
    train_counts = {
        "total": len(y_train),
        "fraud": int(y_train.sum()),
        "legit": int((y_train == 0).sum())
    }
    test_counts = {
        "total": len(y_test),
        "fraud": int(y_test.sum()),
        "legit": int((y_test == 0).sum())
    }
    generate_preprocessing_report(
        inspection, cleaning, train_counts, test_counts, feature_names
    )
    print(f" Preprocessing audit report generated: {REPORT_PATH}")
    print("=" * 65)

    return {
        "paths": paths,
        "train_samples": len(X_train_proc),
        "test_samples": len(X_test_proc),
        "feature_count": len(feature_names),
        "features": feature_names
    }


if __name__ == "__main__":
    run_preprocessing_pipeline()
