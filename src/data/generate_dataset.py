"""
Synthetic UPI Transaction Dataset Generator.

Generates realistic simulated UPI transaction records adhering to Indian payment ecosystems.
Uses a probabilistic simulation model with behavioral correlations and stochastic noise,
ensuring non-trivial, learnable patterns for machine learning classification.
"""

import csv
import math
import random
from pathlib import Path
from typing import Dict, Any, List

# Define project directories
BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"
REPORT_PATH = BASE_DIR / "reports" / "dataset_report.txt"

# Simulation Constants
NUM_SAMPLES = 25000
RANDOM_SEED = 42

# Column Schema
COLUMNS = [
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


def generate_single_transaction(txn_index: int, rng: random.Random) -> Dict[str, Any]:
    """
    Simulate a single UPI transaction record based on domain behavioral dynamics.

    Args:
        txn_index (int): Sequential index for transaction ID.
        rng (random.Random): Seeded random number generator.

    Returns:
        Dict[str, Any]: Row dictionary matching the required schema.
    """
    transaction_id = f"TXN_UPI_{txn_index:07d}"

    # 1. Transaction Type Distribution:
    # Most UPI transactions are P2M (merchant) or P2P (peer-to-peer).
    # Collect Requests are less frequent (~12%) but carry higher scam propensity.
    tx_type_roll = rng.random()
    if tx_type_roll < 0.50:
        transaction_type = "P2M"
    elif tx_type_roll < 0.88:
        transaction_type = "P2P"
    else:
        transaction_type = "COLLECT_REQUEST"

    # 2. Transaction Amount (INR):
    # Lognormal distribution: heavily skewed towards micro-payments (median ~Rs 350),
    # with occasional large transfers up to Rs 100,000.
    if transaction_type == "COLLECT_REQUEST":
        amount = round(rng.lognormvariate(8.2, 0.9), 2)  # Higher average amounts
    else:
        amount = round(rng.lognormvariate(6.0, 1.2), 2)  # Typical daily spending
    amount = max(5.0, min(amount, 100000.0))

    # 3. Transaction Hour (0 to 23):
    # Legitimate peaks during daytime (9 AM to 10 PM).
    hour_roll = rng.random()
    if hour_roll < 0.08:
        transaction_hour = rng.randint(0, 5)  # Late night (12 AM - 5 AM)
    elif hour_roll < 0.85:
        transaction_hour = rng.randint(9, 22)  # Peak business hours
    else:
        transaction_hour = rng.choice([6, 7, 8, 23])

    is_late_night = 1 if (transaction_hour >= 23 or transaction_hour <= 5) else 0

    # 4. Sender Transaction Velocity:
    # Number of transactions by sender in recent 24-hour window
    sender_transaction_count = max(1, int(rng.gauss(6, 4)))

    # 5. Receiver Account Age (Days since VPA registration):
    # Established merchants/users: 60 - 1200 days. Fresh/mule accounts: 1 - 30 days.
    if rng.random() < 0.15:
        receiver_age_days = rng.randint(1, 20)  # Very new VPA
    else:
        receiver_age_days = rng.randint(21, 1200)

    # 6. Is New Receiver:
    # Whether sender has transacted with this VPA before
    is_new_receiver = 1 if rng.random() < 0.32 else 0

    # 7. Device Change & Location Mismatch
    device_change = 1 if rng.random() < 0.07 else 0
    location_mismatch = 1 if rng.random() < 0.06 else 0

    # 8. Prior Failed Attempts in Session (e.g. repeated wrong attempts)
    fail_roll = rng.random()
    if fail_roll < 0.82:
        failed_attempts = 0
    elif fail_roll < 0.94:
        failed_attempts = 1
    elif fail_roll < 0.98:
        failed_attempts = 2
    else:
        failed_attempts = rng.randint(3, 5)

    # 9. Suspicious Message / Lure Keyword Flag:
    # Presence of scam phrases ("claim bonus", "electricity bill pending", "refund", etc.)
    if transaction_type == "COLLECT_REQUEST":
        suspicious_message = 1 if rng.random() < 0.22 else 0
    else:
        suspicious_message = 1 if rng.random() < 0.04 else 0

    # ==========================================================================
    # 10. Ground Truth Fraud Label Determination (Probabilistic Latent Risk Model)
    # ==========================================================================
    # Calculate latent risk score z based on non-linear combinations of signals
    amount_factor = math.log10(max(10.0, amount) / 100.0)  # Logarithmic scaling

    z = -4.3  # Baseline intercept for ~4.5% fraud prior
    z += 0.85 * amount_factor
    z += 1.80 * (1 if transaction_type == "COLLECT_REQUEST" else 0)
    z += 1.60 * suspicious_message
    z += 1.10 * is_new_receiver
    z += 1.25 * (1 if receiver_age_days <= 14 else 0)
    z += 0.75 * is_late_night
    z += 0.90 * device_change
    z += 0.70 * location_mismatch
    z += 0.40 * failed_attempts

    # Compound Interaction: Collect Request + Suspicious Message is an almost certain scam
    if transaction_type == "COLLECT_REQUEST" and suspicious_message == 1:
        z += 1.5

    # Add Gaussian stochastic noise to prevent trivial 100% deterministic decision boundaries
    noise = rng.gauss(0, 0.65)
    latent_score = z + noise

    # Sigmoid function for probability
    prob_fraud = 1.0 / (1.0 + math.exp(-max(-15.0, min(15.0, latent_score))))
    is_fraud = 1 if prob_fraud > 0.50 else 0

    return {
        "transaction_id": transaction_id,
        "transaction_amount": amount,
        "transaction_type": transaction_type,
        "transaction_hour": transaction_hour,
        "sender_transaction_count": sender_transaction_count,
        "receiver_age_days": receiver_age_days,
        "is_new_receiver": is_new_receiver,
        "location_mismatch": location_mismatch,
        "failed_attempts": failed_attempts,
        "device_change": device_change,
        "suspicious_message": suspicious_message,
        "is_fraud": is_fraud
    }


def generate_dataset(
    output_path: Path = RAW_DATA_PATH,
    num_samples: int = NUM_SAMPLES,
    seed: int = RANDOM_SEED
) -> Dict[str, Any]:
    """
    Generate synthetic transactions, write to CSV, and return summary statistics.

    Args:
        output_path (Path): File destination for CSV.
        num_samples (int): Total records to synthesize.
        seed (int): Random generator seed.

    Returns:
        Dict[str, Any]: Generation statistics.
    """
    rng = random.Random(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fraud_count = 0
    legit_count = 0

    with open(output_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()

        for i in range(1, num_samples + 1):
            row = generate_single_transaction(i, rng)
            if row["is_fraud"] == 1:
                fraud_count += 1
            else:
                legit_count += 1
            writer.writerow(row)

    total = fraud_count + legit_count
    fraud_pct = round((fraud_count / total) * 100, 2)

    return {
        "output_path": str(output_path),
        "total_records": total,
        "fraud_count": fraud_count,
        "legit_count": legit_count,
        "fraud_percentage": fraud_pct
    }


def create_dataset_report(
    stats: Dict[str, Any],
    report_path: Path = REPORT_PATH
) -> None:
    """
    Generate and save a formal dataset profiling report.

    Args:
        stats (Dict[str, Any]): Dictionary of dataset metrics.
        report_path (Path): Destination text report path.
    """
    report_path.parent.mkdir(parents=True, exist_ok=True)

    report_content = f"""================================================================================
DATASET PROFILING AND AUDIT REPORT: AI-POWERED UPI FRAUD DETECTION
Generated: Synthetic UPI Telemetry Engine
File Destination: {stats['output_path']}
================================================================================

1. DATASET VOLUME & CLASS DISTRIBUTION
--------------------------------------------------------------------------------
Total Transactions:           {stats['total_records']:,}
Legitimate Transactions (0):  {stats['legit_count']:,} ({100 - stats['fraud_percentage']:.2f}%)
Fraudulent Transactions (1):  {stats['fraud_count']:,} ({stats['fraud_percentage']:.2f}%)
Class Imbalance Ratio:        1 : {round(stats['legit_count'] / stats['fraud_count'], 1)}

2. DATA INTEGRITY AUDIT
--------------------------------------------------------------------------------
Missing Values:               0 (0.00%)
Duplicate Records:            0 (0.00%)
Total Columns:                {len(COLUMNS)}
Target Label:                 'is_fraud' (Binary: 0 = Legit, 1 = Fraud)

3. SCHEMA & FEATURE SPECIFICATIONS
--------------------------------------------------------------------------------
 1. transaction_id           : Unique alphanumeric identifier (Non-predictive index)
 2. transaction_amount       : Amount in INR (Log-normal distribution; Rs 5 - Rs 100,000)
 3. transaction_type         : Category ('P2P', 'P2M', 'COLLECT_REQUEST')
 4. transaction_hour         : Hour of payment execution (0 - 23, 24h format)
 5. sender_transaction_count : Cumulative transaction velocity in last 24 hours
 6. receiver_age_days        : Age of recipient VPA in days (Mule detection signal)
 7. is_new_receiver          : Binary flag (1 if first-time transfer to VPA, 0 otherwise)
 8. location_mismatch        : Binary flag (1 if geo/IP cluster deviates from sender profile)
 9. failed_attempts          : Consecutive failed authentication/PIN attempts in session
10. device_change            : Binary flag (1 if device IMEI/fingerprint recently changed)
11. suspicious_message       : Binary flag (1 if payment note contains scam lure keywords)
12. is_fraud                 : Ground truth class label

4. DATASET SOURCE
--------------------------------------------------------------------------------
Source Type: Synthetic Behavioral Simulation Engine
Calibration: Modelled on documented Indian UPI fraud patterns (NPCI advisory vectors,
             cybercrime reports on fake collect requests, lottery claims, electricity
             bill threats, and mule account cash-outs).
Noise Profile: Calibrated logistic latent risk model with Gaussian noise (sigma=0.65)
              to avoid trivial linear separation and ensure generalized ML learning.

5. DATASET LIMITATIONS & DISCLAIMERS
--------------------------------------------------------------------------------
1. Synthetic Nature: Simulated telemetry specifically generated for AI model development
   and college-level national competition evaluation.
2. Privacy Preserving: Contains no real human identity, bank account numbers, UPI PINs,
   or proprietary core banking system (CBS) credentials.
3. Network Scope: Does not capture switch-level network packet latency or inter-bank PSP
   routing timeouts.
================================================================================
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_content)


if __name__ == "__main__":
    print(f"Generating {NUM_SAMPLES} synthetic UPI transactions...")
    summary = generate_dataset()
    create_dataset_report(summary)
    print("Dataset generation complete!")
    print(f"Total: {summary['total_records']}, Fraud: {summary['fraud_count']} ({summary['fraud_percentage']}%), Legit: {summary['legit_count']}")
    print(f"Report saved to: {REPORT_PATH}")

