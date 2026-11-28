"""
Sample Transaction Evaluation Script.

Runs the UPI Fraud Detection Engine on a diverse suite of hypothetical transaction scenarios
and writes a diagnostic log to reports/sample_fraud_predictions.csv.
"""

from pathlib import Path
import csv
import sys
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.services.fraud_detector import UPIFraudDetector

OUTPUT_CSV = BASE_DIR / "reports" / "sample_fraud_predictions.csv"

# Diverse realistic scenarios for demonstration
SAMPLE_SCENARIOS = [
    {
        "scenario_name": "Routine Grocery Store Payment",
        "txn": {
            "transaction_amount": 250.0,
            "transaction_type": "P2M",
            "transaction_hour": 14,
            "sender_transaction_count": 4,
            "receiver_age_days": 450,
            "is_new_receiver": 0,
            "location_mismatch": 0,
            "failed_attempts": 0,
            "device_change": 0,
            "suspicious_message": 0
        }
    },
    {
        "scenario_name": "Family Member Peer Transfer",
        "txn": {
            "transaction_amount": 1500.0,
            "transaction_type": "P2P",
            "transaction_hour": 18,
            "sender_transaction_count": 3,
            "receiver_age_days": 820,
            "is_new_receiver": 0,
            "location_mismatch": 0,
            "failed_attempts": 0,
            "device_change": 0,
            "suspicious_message": 0
        }
    },
    {
        "scenario_name": "Late-Night Transfer to New Contact",
        "txn": {
            "transaction_amount": 4200.0,
            "transaction_type": "P2P",
            "transaction_hour": 2,
            "sender_transaction_count": 8,
            "receiver_age_days": 35,
            "is_new_receiver": 1,
            "location_mismatch": 0,
            "failed_attempts": 1,
            "device_change": 0,
            "suspicious_message": 0
        }
    },
    {
        "scenario_name": "Fake Electricity Bill Collect Request Scam",
        "txn": {
            "transaction_amount": 14500.0,
            "transaction_type": "COLLECT_REQUEST",
            "transaction_hour": 20,
            "sender_transaction_count": 5,
            "receiver_age_days": 7,
            "is_new_receiver": 1,
            "location_mismatch": 0,
            "failed_attempts": 0,
            "device_change": 0,
            "suspicious_message": 1
        }
    },
    {
        "scenario_name": "Account Takeover (New Device + Geo Mismatch)",
        "txn": {
            "transaction_amount": 75000.0,
            "transaction_type": "P2P",
            "transaction_hour": 3,
            "sender_transaction_count": 16,
            "receiver_age_days": 10,
            "is_new_receiver": 1,
            "location_mismatch": 1,
            "failed_attempts": 3,
            "device_change": 1,
            "suspicious_message": 0
        }
    },
    {
        "scenario_name": "Unsolicited Cash-Out Collect Request",
        "txn": {
            "transaction_amount": 8900.0,
            "transaction_type": "COLLECT_REQUEST",
            "transaction_hour": 11,
            "sender_transaction_count": 2,
            "receiver_age_days": 14,
            "is_new_receiver": 1,
            "location_mismatch": 0,
            "failed_attempts": 1,
            "device_change": 0,
            "suspicious_message": 0
        }
    }
]


def evaluate_sample_scenarios() -> pd.DataFrame:
    """Evaluate all hypothetical scenarios and save diagnostic CSV."""
    detector = UPIFraudDetector()
    records = []

    print("=" * 65)
    print(" EVALUATING SAMPLE UPI TRANSACTIONS WITH FRAUD ENGINE")
    print("=" * 65)

    for item in SAMPLE_SCENARIOS:
        name = item["scenario_name"]
        raw = item["txn"]
        result = detector.predict_transaction(raw)

        pred = result["prediction"]
        risk = result["risk_assessment"]
        explanations = " | ".join(result["risk_explanations"])

        record = {
            "scenario_name": name,
            "transaction_amount": raw["transaction_amount"],
            "transaction_type": raw["transaction_type"],
            "predicted_fraud_probability": pred["fraud_probability"],
            "predicted_class": pred["predicted_label"],
            "risk_score_100": risk["risk_score"],
            "risk_category": risk["risk_category"],
            "risk_explanations": explanations,
            "recommended_action": risk["recommended_action"],
            "disclaimer": "Simulated model prediction; not verified real-world banking outcome."
        }
        records.append(record)

        print(f"\nScenario: {name}")
        print(f"  Amount: Rs {raw['transaction_amount']:,.2f} | Type: {raw['transaction_type']}")
        print(f"  P(Fraud): {pred['fraud_probability']:.4f} -> Tier: [{risk['risk_category']}] (Score: {risk['risk_score']}/100)")
        print(f"  Top Explanation: {result['risk_explanations'][0]}")

    df_results = pd.DataFrame(records)
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_results.to_csv(OUTPUT_CSV, index=False)

    print("\n" + "=" * 65)
    print(f" Sample predictions saved to: {OUTPUT_CSV}")
    print("=" * 65)
    return df_results


if __name__ == "__main__":
    evaluate_sample_scenarios()

