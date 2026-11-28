"""
Data Loading and Validation Module.

Provides reusable utilities to locate, load, validate schema integrity, and inspect
UPI transaction datasets from data/raw/ or custom paths.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import sys

# Default raw data path
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"

# Expected schema for UPI transaction dataset
EXPECTED_COLUMNS = [
    "transaction_id",
    "transaction_amount",
    "transaction_type",
    "transaction_hour",
    "sender_transaction_count",
    "receiver_age_days",
    "is_new_receiver",
    "location_mismatch",
    "failed_attempts",
    "device_change",
    "suspicious_message",
    "is_fraud"
]

TARGET_COLUMN = "is_fraud"


def check_dataset_exists(file_path: Union[str, Path] = DEFAULT_RAW_DATA_PATH) -> bool:
    """
    Verify whether the target dataset file exists on disk.

    Args:
        file_path (Union[str, Path]): Path to target CSV.

    Returns:
        bool: True if file exists and is a regular file, False otherwise.
    """
    path = Path(file_path)
    return path.is_file()


def load_raw_transactions(
    file_path: Union[str, Path] = DEFAULT_RAW_DATA_PATH,
    verbose: bool = True
):
    """
    Load UPI transactions dataset from CSV with validation and dimension reporting.

    Args:
        file_path (Union[str, Path]): Path to the transactions CSV file.
        verbose (bool): If True, prints dimensions, column names, and target identification.

    Returns:
        pd.DataFrame: Loaded dataset as a pandas DataFrame.

    Raises:
        FileNotFoundError: If the file does not exist, with troubleshooting guidance.
        ValueError: If the file is empty or corrupted.
    """
    path = Path(file_path).resolve()

    if not path.exists():
        raise FileNotFoundError(
            f"\n[ERROR] Dataset not found at: '{path}'\n"
            f"Please ensure the dataset file exists in 'data/raw/'.\n"
            f"You can generate the synthetic dataset by running:\n"
            f"  python src/data/generate_dataset.py"
        )

    try:
        import pandas as pd
    except ImportError:
        raise ImportError(
            "[ERROR] 'pandas' is not installed in the active environment. "
            "Please run: python -m pip install -r requirements.txt"
        )

    try:
        df = pd.read_csv(path)
    except Exception as e:
        raise ValueError(f"Failed to read CSV dataset from '{path}': {str(e)}") from e

    if df.empty:
        raise ValueError(f"Dataset at '{path}' is empty (0 records).")

    # Schema and Target Identification
    validation_info = validate_dataset_schema(df, EXPECTED_COLUMNS, TARGET_COLUMN)

    if verbose:
        print("=" * 65)
        print(" UPI TRANSACTION DATASET INGESTION SUMMARY")
        print("=" * 65)
        print(f" Source File        : {path.name}")
        print(f" Full Path          : {path}")
        print(f" Dimensions         : {df.shape[0]:,} Rows × {df.shape[1]} Columns")
        print(f" Target Label Column: '{TARGET_COLUMN}' (Identified: {validation_info['target_found']})")
        
        if validation_info["target_found"]:
            fraud_count = int(df[TARGET_COLUMN].sum())
            total = len(df)
            pct = (fraud_count / total) * 100
            print(f" Target Breakdown   : Legit = {total - fraud_count:,} | Fraud = {fraud_count:,} ({pct:.2f}%)")

        print("\n Column Names:")
        for idx, col in enumerate(df.columns, start=1):
            dtype_str = str(df[col].dtype)
            print(f"   {idx:2d}. {col:<26} [{dtype_str}]")

        if validation_info["missing_columns"]:
            print(f"\n [WARNING] Missing Expected Columns: {validation_info['missing_columns']}")
        else:
            print("\n [OK] All expected schema columns are present.")
        print("=" * 65)

    return df


def validate_dataset_schema(
    df,
    expected_cols: Optional[List[str]] = None,
    target_col: str = TARGET_COLUMN
) -> Dict[str, Any]:
    """
    Validate that a DataFrame conforms to expected columns and contains the target label.

    Args:
        df (pd.DataFrame): DataFrame to inspect.
        expected_cols (List[str], optional): List of required column names.
        target_col (str): Name of the binary target label column.

    Returns:
        Dict[str, Any]: Validation results with presence flags and missing column lists.
    """
    expected = expected_cols or EXPECTED_COLUMNS
    actual_cols = list(df.columns)

    missing_cols = [col for col in expected if col not in actual_cols]
    target_found = target_col in actual_cols

    return {
        "is_valid": len(missing_cols) == 0 and target_found,
        "missing_columns": missing_cols,
        "target_found": target_found,
        "column_count": len(actual_cols),
        "row_count": len(df)
    }


if __name__ == "__main__":
    try:
        load_raw_transactions(DEFAULT_RAW_DATA_PATH, verbose=True)
    except Exception as err:
        print(f"Validation Error: {err}")
        sys.exit(1)
