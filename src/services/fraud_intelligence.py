"""
Fraud Intelligence and Pattern Detection Engine.

Analyzes transaction telemetry, identifies multi-factor behavioral anomalies,
extracts fraud syndicate patterns, and provides comprehensive threat intelligence.
Operates independently of UI layers and supports batch dataset scanning.
"""

from typing import Dict, Any, List, Optional, Tuple, Union
from datetime import datetime
import numpy as np
import pandas as pd

from src.services.fraud_detector import UPIFraudDetector

# Baseline empirical thresholds calibrated from training data
DEFAULT_HIGH_AMOUNT_THRESHOLD = 3335.20
DEFAULT_VELOCITY_THRESHOLD = 8
DEFAULT_MULE_ACCOUNT_MAX_DAYS = 14
OFF_PEAK_HOURS = set(range(0, 6))  # 00:00 to 05:59 AM


class FraudPatternDetector:
    """Detects suspicious transaction patterns and behavioral irregularities."""

    def __init__(
        self,
        high_amount_threshold: float = DEFAULT_HIGH_AMOUNT_THRESHOLD,
        velocity_threshold: int = DEFAULT_VELOCITY_THRESHOLD,
        mule_account_max_days: int = DEFAULT_MULE_ACCOUNT_MAX_DAYS
    ):
        self.high_amount_threshold = high_amount_threshold
        self.velocity_threshold = velocity_threshold
        self.mule_account_max_days = mule_account_max_days

    def evaluate_single_transaction(self, txn: Dict[str, Any]) -> List[str]:
        """
        Evaluate an individual transaction against the 8 core fraud patterns.

        Args:
            txn (Dict[str, Any]): Transaction dictionary.

        Returns:
            List[str]: Names of all detected suspicious patterns.
        """
        patterns = []

        # 1. Multiple transactions within short time (High Velocity Burst)
        tx_count = txn.get("sender_transaction_count", 0)
        if tx_count >= self.velocity_threshold:
            patterns.append(f"High Velocity Burst ({tx_count} transfers in past 24h)")

        # 2. Repeated transactions to newly added receivers
        is_new = txn.get("is_new_receiver", 0) == 1
        recv_age = txn.get("receiver_age_days", 999)
        if is_new and recv_age <= self.mule_account_max_days:
            patterns.append(f"Transfer to Young/Unverified VPA ({recv_age} days old)")

        # 3. Unusually high transaction amounts
        amount = txn.get("transaction_amount", 0.0)
        if amount > self.high_amount_threshold:
            patterns.append(f"High-Value Transaction Anomaly (₹{amount:,.2f} > ₹{self.high_amount_threshold:,.2f})")

        # 4. Multiple failed payment attempts (Authentication Distress)
        fails = txn.get("failed_attempts", 0)
        if fails >= 2:
            patterns.append(f"Authentication Distress ({fails} prior failed attempts)")

        # 5. Sudden changes in transaction location
        if txn.get("location_mismatch", 0) == 1:
            patterns.append("Geographic Location Mismatch Anomaly")

        # 6. Unusual nighttime transaction activity
        hour = txn.get("transaction_hour", 12)
        if hour in OFF_PEAK_HOURS:
            patterns.append(f"Off-Peak Nighttime Activity ({hour:02d}:00 hours)")

        # 7. Repeated transactions involving suspicious receivers (Mule / Collect)
        tx_type = str(txn.get("transaction_type", "")).upper()
        if tx_type == "COLLECT_REQUEST" and (is_new or txn.get("suspicious_message", 0) == 1):
            patterns.append("Suspicious Collect Request Channel Solicitation")

        # 8. Device alteration coupled with anomaly flags
        dev_change = txn.get("device_change", 0) == 1
        if dev_change and (is_new or txn.get("location_mismatch", 0) == 1 or fails >= 1):
            patterns.append("High-Risk Device Alteration / SIM Swap Anomaly")

        return patterns

    def scan_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Scan a full dataset of transactions and annotate each row with active pattern flags.

        Args:
            df (pd.DataFrame): DataFrame with transaction telemetry.

        Returns:
            pd.DataFrame: Augmented DataFrame with pattern indicators and counts.
        """
        if df.empty:
            return df.copy()

        df_out = df.copy()

        # Vectorized rule evaluations
        df_out["pattern_velocity_burst"] = df_out["sender_transaction_count"] >= self.velocity_threshold
        df_out["pattern_young_new_receiver"] = (df_out["is_new_receiver"] == 1) & (df_out["receiver_age_days"] <= self.mule_account_max_days)
        df_out["pattern_high_amount"] = df_out["transaction_amount"] > self.high_amount_threshold
        df_out["pattern_failed_attempts"] = df_out["failed_attempts"] >= 2
        df_out["pattern_location_mismatch"] = df_out["location_mismatch"] == 1
        df_out["pattern_night_activity"] = df_out["transaction_hour"].isin(OFF_PEAK_HOURS)
        df_out["pattern_suspicious_collect"] = (df_out["transaction_type"] == "COLLECT_REQUEST") & (
            (df_out["is_new_receiver"] == 1) | (df_out["suspicious_message"] == 1)
        )
        df_out["pattern_device_anomaly"] = (df_out["device_change"] == 1) & (
            (df_out["is_new_receiver"] == 1) | (df_out["location_mismatch"] == 1) | (df_out["failed_attempts"] >= 1)
        )

        pattern_cols = [
            "pattern_velocity_burst",
            "pattern_young_new_receiver",
            "pattern_high_amount",
            "pattern_failed_attempts",
            "pattern_location_mismatch",
            "pattern_night_activity",
            "pattern_suspicious_collect",
            "pattern_device_anomaly"
        ]

        df_out["total_active_patterns"] = df_out[pattern_cols].sum(axis=1)
        df_out["is_pattern_suspicious"] = df_out["total_active_patterns"] >= 2

        return df_out


class BehavioralAnalyzer:
    """Analyzes aggregate behavioral distributions across populations."""

    @staticmethod
    def compute_behavioral_benchmarks(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Compute comparative metrics contrasting normal vs. anomalous behavior.

        Args:
            df (pd.DataFrame): Dataset with transactions.

        Returns:
            Dict[str, Any]: Descriptive behavioral statistics.
        """
        if df.empty:
            return {
                "total_records": 0,
                "avg_amount": 0.0,
                "fraud_rate": 0.0
            }

        total = len(df)
        is_fraud_col = "is_fraud" in df.columns

        avg_amount = float(df["transaction_amount"].mean())
        median_amount = float(df["transaction_amount"].median())
        p90_amount = float(df["transaction_amount"].quantile(0.90))

        # Velocity stats
        avg_velocity = float(df["sender_transaction_count"].mean())
        p90_velocity = float(df["sender_transaction_count"].quantile(0.90))

        # Segmentation by fraud if available
        fraud_summary = {}
        if is_fraud_col:
            fraud_df = df[df["is_fraud"] == 1]
            legit_df = df[df["is_fraud"] == 0]

            fraud_summary = {
                "fraud_count": int(len(fraud_df)),
                "fraud_rate_pct": round(float(len(fraud_df) / total * 100), 2),
                "fraud_avg_amount": round(float(fraud_df["transaction_amount"].mean()), 2),
                "legit_avg_amount": round(float(legit_df["transaction_amount"].mean()), 2),
                "fraud_night_pct": round(float(fraud_df["transaction_hour"].isin(OFF_PEAK_HOURS).mean() * 100), 2),
                "legit_night_pct": round(float(legit_df["transaction_hour"].isin(OFF_PEAK_HOURS).mean() * 100), 2),
                "fraud_new_receiver_pct": round(float(fraud_df["is_new_receiver"].mean() * 100), 2),
                "legit_new_receiver_pct": round(float(legit_df["is_new_receiver"].mean() * 100), 2),
                "fraud_collect_pct": round(float((fraud_df["transaction_type"] == "COLLECT_REQUEST").mean() * 100), 2),
                "legit_collect_pct": round(float((legit_df["transaction_type"] == "COLLECT_REQUEST").mean() * 100), 2)
            }

        return {
            "total_records": total,
            "avg_amount": round(avg_amount, 2),
            "median_amount": round(median_amount, 2),
            "p90_amount": round(p90_amount, 2),
            "avg_velocity": round(avg_velocity, 2),
            "p90_velocity": round(p90_velocity, 2),
            "fraud_summary": fraud_summary,
            "data_source_note": "Evaluated on calibrated synthetic UPI telemetry mimicking authentic NPCI and RBI fraud dynamics."
        }


class FraudInvestigationEngine:
    """Orchestrates individual transaction investigations with pattern and XAI attribution."""

    def __init__(self, detector: Optional[UPIFraudDetector] = None):
        self.detector = detector or UPIFraudDetector()
        self.pattern_detector = FraudPatternDetector()

    def investigate_by_id(
        self,
        transaction_id: str,
        df: pd.DataFrame
    ) -> Dict[str, Any]:
        """
        Perform in-depth forensic investigation of a specific transaction ID.

        Args:
            transaction_id (str): ID to locate in dataset.
            df (pd.DataFrame): Dataset containing the transaction.

        Returns:
            Dict[str, Any]: Forensic case file with model prediction, patterns, and XAI.
        """
        if df.empty:
            raise ValueError("Transaction dataset is empty.")

        row_matches = df[df["transaction_id"] == transaction_id]
        if row_matches.empty:
            raise ValueError(f"Transaction ID '{transaction_id}' not found in dataset.")

        row = row_matches.iloc[0].to_dict()

        # 1. Detect Suspicious Patterns
        detected_patterns = self.pattern_detector.evaluate_single_transaction(row)

        # 2. Run Model Inference
        raw_txn = {
            "transaction_amount": float(row["transaction_amount"]),
            "transaction_type": str(row["transaction_type"]),
            "transaction_hour": int(row["transaction_hour"]),
            "sender_transaction_count": int(row["sender_transaction_count"]),
            "receiver_age_days": int(row["receiver_age_days"]),
            "is_new_receiver": int(row["is_new_receiver"]),
            "location_mismatch": int(row["location_mismatch"]),
            "failed_attempts": int(row["failed_attempts"]),
            "device_change": int(row["device_change"]),
            "suspicious_message": int(row.get("suspicious_message", 0))
        }

        detector_result = self.detector.predict_transaction(raw_txn)

        return {
            "case_id": f"CASE-{transaction_id}",
            "transaction_id": transaction_id,
            "investigation_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "raw_attributes": row,
            "fraud_probability": detector_result["prediction"]["fraud_probability"],
            "risk_category": detector_result["risk_assessment"]["risk_category"],
            "risk_score": detector_result["risk_assessment"]["risk_score"],
            "domain_override": detector_result["risk_assessment"]["domain_override_applied"],
            "detected_patterns": detected_patterns,
            "pattern_count": len(detected_patterns),
            "model_explanations": detector_result["risk_explanations"],
            "factors_increasing_risk": detector_result["factors_increasing_risk"],
            "factors_decreasing_risk": detector_result["factors_decreasing_risk"],
            "recommended_action": detector_result["risk_assessment"]["recommended_action"]
        }


class IntelligenceReportGenerator:
    """Generates structured audit and threat intelligence reports."""

    @staticmethod
    def generate_report_dict(
        df_scanned: pd.DataFrame,
        benchmarks: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Assemble comprehensive intelligence report summary.
        """
        if df_scanned.empty:
            return {
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "total_records_analyzed": 0,
                "pattern_suspicious_count": 0,
                "pattern_suspicious_pct": 0.0,
                "high_risk_pattern_count": 0,
                "benchmarks": benchmarks or {},
                "pattern_frequencies": {},
                "recommendations": [],
                "summary": "No data available."
            }

        total = len(df_scanned)
        pattern_suspicious = int(df_scanned.get("is_pattern_suspicious", pd.Series([False]*total)).sum())
        high_risk_estimate = int((df_scanned.get("total_active_patterns", pd.Series([0]*total)) >= 3).sum())

        pattern_frequencies = {
            "High Velocity Bursts": int(df_scanned.get("pattern_velocity_burst", pd.Series([False])).sum()),
            "Young Mule Receiver Accounts": int(df_scanned.get("pattern_young_new_receiver", pd.Series([False])).sum()),
            "High-Value Transaction Anomalies": int(df_scanned.get("pattern_high_amount", pd.Series([False])).sum()),
            "Authentication Distress (>=2 fails)": int(df_scanned.get("pattern_failed_attempts", pd.Series([False])).sum()),
            "Location Mismatches": int(df_scanned.get("pattern_location_mismatch", pd.Series([False])).sum()),
            "Off-Peak Night Transits": int(df_scanned.get("pattern_night_activity", pd.Series([False])).sum()),
            "Suspicious Collect Requests": int(df_scanned.get("pattern_suspicious_collect", pd.Series([False])).sum()),
            "Device Swaps with Anomalies": int(df_scanned.get("pattern_device_anomaly", pd.Series([False])).sum())
        }

        return {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_records_analyzed": total,
            "pattern_suspicious_count": pattern_suspicious,
            "pattern_suspicious_pct": round(pattern_suspicious / total * 100, 2),
            "high_risk_pattern_count": high_risk_estimate,
            "benchmarks": benchmarks,
            "pattern_frequencies": pattern_frequencies,
            "recommendations": [
                "Implement cognitive cooling delays for first-time transfers > ₹3,000 initiated between 00:00 and 05:00 AM.",
                "Mandate explicit pull-payment acknowledgement dialogs for all inbound Collect Requests.",
                "Enforce secondary verification (e.g. biometric re-auth) when concurrent device swap and geo-mismatch are detected."
            ]
        }

    @staticmethod
    def format_report_as_text(report_dict: Dict[str, Any]) -> str:
        """Convert intelligence report dict to formatted text."""
        freq_lines = "\n".join([f"  - {k:<38}: {v:,}" for k, v in report_dict.get("pattern_frequencies", {}).items()])
        rec_lines = "\n".join([f"  {idx}. {r}" for idx, r in enumerate(report_dict.get("recommendations", []), 1)])

        return f"""================================================================================
UPI FRAUD INTELLIGENCE & PATTERN SURVEILLANCE REPORT
Generated: {report_dict.get('generated_at')}
Dataset Volume: {report_dict.get('total_records_analyzed', 0):,} Transactions
================================================================================

1. EXECUTIVE THREAT TELEMETRY
--------------------------------------------------------------------------------
Total Transactions Analyzed:          {report_dict.get('total_records_analyzed', 0):,}
Pattern-Flagged Suspicious Count:    {report_dict.get('pattern_suspicious_count', 0):,} ({report_dict.get('pattern_suspicious_pct', 0)}%)
High-Risk Multi-Anomaly Records:     {report_dict.get('high_risk_pattern_count', 0):,}

2. PATTERN DETECTION FREQUENCY (POPULATION-WIDE)
--------------------------------------------------------------------------------
{freq_lines}

3. BEHAVIORAL BENCHMARKS & BASELINES
--------------------------------------------------------------------------------
Average Transaction Amount:          ₹{report_dict.get('benchmarks', {}).get('avg_amount', 0):,.2f}
90th Percentile Amount:              ₹{report_dict.get('benchmarks', {}).get('p90_amount', 0):,.2f}
Average 24h Velocity Count:          {report_dict.get('benchmarks', {}).get('avg_velocity', 0)} transfers
Baseline Fraud Incidence Rate:       {report_dict.get('benchmarks', {}).get('fraud_summary', {}).get('fraud_rate_pct', 'N/A')}%

4. RECOMMENDED INSTITUTIONAL & USER SAFETY ACTIONS
--------------------------------------------------------------------------------
{rec_lines}

5. ETHICAL & REGULATORY NOTICE
--------------------------------------------------------------------------------
All metrics reflect synthetic calibrated research telemetry. This report does 
not contain actual personal identifiable financial data or bank credentials.
================================================================================
"""
