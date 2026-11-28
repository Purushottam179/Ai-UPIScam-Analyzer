"""
Test Suite: Dataset Ingestion and Schema Verification.

Validates that upi_transactions.csv:
1. Exists and loads successfully.
2. Contains all required 12 columns.
3. Is non-empty with at least 20,000 records.
4. Contains valid binary target labels (0 and 1) with realistic class imbalance.
"""

import csv
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"

REQUIRED_COLUMNS = [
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


def test_dataset_file_exists():
    """Verify that upi_transactions.csv is present in data/raw/."""
    assert DATASET_PATH.exists(), f"Dataset file does not exist at {DATASET_PATH}"
    assert DATASET_PATH.stat().st_size > 0, "Dataset file is 0 bytes (empty)."


def test_dataset_schema_and_columns():
    """Verify that all required columns are present in the CSV header."""
    with open(DATASET_PATH, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)

    for col in REQUIRED_COLUMNS:
        assert col in header, f"Required column '{col}' is missing from header."
    assert len(header) == len(REQUIRED_COLUMNS), f"Expected {len(REQUIRED_COLUMNS)} columns, got {len(header)}."


def test_dataset_volume_and_non_empty():
    """Verify dataset contains at least 20,000 rows."""
    row_count = 0
    with open(DATASET_PATH, mode="r", encoding="utf-8") as f:
        reader = csv.reader(f)
        _ = next(reader)  # Skip header
        for _ in reader:
            row_count += 1

    assert row_count >= 20000, f"Expected at least 20,000 transactions, found {row_count}"


def test_fraud_labels_are_binary():
    """Verify that target 'is_fraud' column contains strictly valid 0 and 1 values."""
    with open(DATASET_PATH, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fraud_labels = set()
        fraud_count = 0
        total_count = 0

        for row in reader:
            val = int(row["is_fraud"])
            fraud_labels.add(val)
            if val == 1:
                fraud_count += 1
            total_count += 1

    assert fraud_labels.issubset({0, 1}), f"Unexpected label values found: {fraud_labels}"
    assert 0 in fraud_labels, "No legitimate (0) transactions found in dataset."
    assert 1 in fraud_labels, "No fraudulent (1) transactions found in dataset."

    fraud_rate = (fraud_count / total_count) * 100
    assert 1.0 <= fraud_rate <= 20.0, f"Fraud rate {fraud_rate:.2f}% outside realistic bounds (1-20%)."


def test_numeric_ranges_and_types():
    """Verify data types and boundary values for critical numeric features."""
    with open(DATASET_PATH, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            amount = float(row["transaction_amount"])
            hour = int(row["transaction_hour"])
            is_new = int(row["is_new_receiver"])

            assert amount > 0, f"Row {idx}: Amount must be positive."
            assert 0 <= hour <= 23, f"Row {idx}: Hour must be 0-23."
            assert is_new in (0, 1), f"Row {idx}: is_new_receiver must be 0 or 1."

            if idx >= 500:  # Sample first 500 rows for fast execution
                break


if __name__ == "__main__":
    print("Running dataset verification tests...")
    test_dataset_file_exists()
    print("  [PASS] Dataset file exists and is non-empty.")
    test_dataset_schema_and_columns()
    print("  [PASS] Schema contains all 12 required columns.")
    test_dataset_volume_and_non_empty()
    print("  [PASS] Volume check passed (>= 20,000 records).")
    test_fraud_labels_are_binary()
    print("  [PASS] Target labels are strictly binary with realistic imbalance.")
    test_numeric_ranges_and_types()
    print("  [PASS] Feature ranges and types valid.")
    print("\nAll dataset verification tests passed successfully!")

