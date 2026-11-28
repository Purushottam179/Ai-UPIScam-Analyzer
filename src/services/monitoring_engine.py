"""
Live Fraud Monitoring Engine.

Orchestrates simulated transaction ingestion, executes real-time machine learning
inference using UPIFraudDetector, detects behavioral threat patterns, and manages
the life cycle of security alerts for fintech security teams.
Decoupled from Streamlit UI components for comprehensive testability.
"""

from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

from src.services.fraud_detector import UPIFraudDetector
from src.services.fraud_intelligence import FraudPatternDetector


class FraudMonitoringEngine:
    """
    Core engine managing live-style transaction surveillance, threat alerting,
    and forensic triage.
    """

    def __init__(
        self,
        fraud_detector: Optional[UPIFraudDetector] = None,
        pattern_detector: Optional[FraudPatternDetector] = None
    ):
        """
        Initialize the monitoring engine with detection dependencies.

        Args:
            fraud_detector: Instance of fitted UPIFraudDetector.
            pattern_detector: Instance of FraudPatternDetector.

        Raises:
            RuntimeError: If fraud detection model artifacts cannot be loaded.
        """
        try:
            self.detector = fraud_detector or UPIFraudDetector()
        except Exception as e:
            raise RuntimeError(
                f"Fraud Monitoring Engine failed to initialize UPIFraudDetector: {str(e)}"
            ) from e

        self.pattern_detector = pattern_detector or FraudPatternDetector()
        self.alert_counter = 5000

    def process_transaction(self, raw_txn: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a single simulated transaction through ML inference and pattern rules.

        Args:
            raw_txn (Dict[str, Any]): Raw transaction payload.

        Returns:
            Dict[str, Any]: Comprehensive surveillance record.
        """
        if self.detector is None:
            raise RuntimeError("Fraud Detection Engine is offline. Cannot process transactions.")

        # 1. Run inference through champion model
        prediction_result = self.detector.predict_transaction(raw_txn)

        # 2. Evaluate behavioral anomaly patterns
        detected_patterns = self.pattern_detector.evaluate_single_transaction(raw_txn)

        # 3. Extract core telemetry
        prob_fraud = float(prediction_result["prediction"]["fraud_probability"])
        risk_category = str(prediction_result["risk_assessment"]["risk_category"])
        risk_score = float(prediction_result["risk_assessment"]["risk_score"])
        color_badge = str(prediction_result["risk_assessment"]["color_badge"])
        recommended_action = str(prediction_result["risk_assessment"]["recommended_action"])
        explanations = list(prediction_result.get("risk_explanations", []))
        shap_factors = prediction_result.get("factors_increasing_risk", [])

        # 4. Formulate alert if risk criteria are met
        alert = self._evaluate_and_create_alert(
            raw_txn=raw_txn,
            prob_fraud=prob_fraud,
            risk_category=risk_category,
            detected_patterns=detected_patterns,
            recommended_action=recommended_action,
            domain_override=prediction_result["risk_assessment"].get("domain_override_applied", False)
        )

        txn_record = {
            "transaction_id": raw_txn.get("transaction_id", f"SIM-TXN-{datetime.now().strftime('%M%S')}"),
            "timestamp": raw_txn.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            "receiver_name": raw_txn.get("receiver_name", "Unknown Receiver"),
            "receiver_upi_id": raw_txn.get("receiver_upi_id", "unknown@upi"),
            "transaction_amount": float(raw_txn.get("transaction_amount", 0.0)),
            "transaction_type": str(raw_txn.get("transaction_type", "P2P")),
            "fraud_probability": round(prob_fraud, 4),
            "risk_category": risk_category,
            "risk_score": round(risk_score, 1),
            "color_badge": color_badge,
            "detected_patterns": detected_patterns,
            "pattern_count": len(detected_patterns),
            "risk_explanations": explanations,
            "shap_attribution": prediction_result.get("shap_attribution", {}),
            "factors_increasing_risk": shap_factors,
            "factors_decreasing_risk": prediction_result.get("factors_decreasing_risk", []),
            "recommended_action": recommended_action,
            "has_alert": alert is not None,
            "alert_id": alert["alert_id"] if alert else None,
            "raw_input": raw_txn,
        }

        return txn_record, alert

    def _evaluate_and_create_alert(
        self,
        raw_txn: Dict[str, Any],
        prob_fraud: float,
        risk_category: str,
        detected_patterns: List[str],
        recommended_action: str,
        domain_override: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Determine if a transaction warrants a security alert and assign severity.

        Returns:
            Optional[Dict[str, Any]]: Alert payload or None if transaction is normal.
        """
        severity = None

        if "HIGH" in risk_category or prob_fraud >= 0.70 or domain_override:
            severity = "CRITICAL"
        elif prob_fraud >= 0.50 or len(detected_patterns) >= 2:
            severity = "HIGH"
        elif "MEDIUM" in risk_category or "SUSPICIOUS" in risk_category or prob_fraud >= 0.30:
            severity = "MEDIUM"
        elif len(detected_patterns) >= 1 and prob_fraud >= 0.20:
            severity = "LOW"

        if severity is None:
            return None

        self.alert_counter += 1
        alert_id = f"ALT-SIM-{self.alert_counter:05d}"
        txn_id = raw_txn.get("transaction_id", "UNKNOWN-TXN")

        pattern_summary = ", ".join(detected_patterns) if detected_patterns else "High Model Probability"
        reason = (
            f"Model Fraud Probability ({prob_fraud:.1%}) exceeded threshold (τ = 0.30). "
            f"Indicators: {pattern_summary}."
        )

        return {
            "alert_id": alert_id,
            "transaction_id": txn_id,
            "timestamp": raw_txn.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            "severity": severity,
            "fraud_probability": round(prob_fraud, 4),
            "risk_category": risk_category,
            "receiver_name": raw_txn.get("receiver_name", "Unknown"),
            "receiver_upi_id": raw_txn.get("receiver_upi_id", "unknown@upi"),
            "transaction_amount": float(raw_txn.get("transaction_amount", 0.0)),
            "reason": reason,
            "detected_patterns": detected_patterns,
            "recommended_action": recommended_action,
            "reviewed": False,
            "reviewed_at": None,
            "review_notes": ""
        }

    def process_and_ingest(
        self,
        raw_txn: Dict[str, Any],
        history: List[Dict[str, Any]],
        alerts: List[Dict[str, Any]],
        max_history: int = 500,
        max_alerts: int = 200
    ) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
        """
        Process transaction and ingest into history and alert stores with size capping.

        Args:
            raw_txn: Input transaction parameters.
            history: Mutable transaction history list.
            alerts: Mutable alerts list.
            max_history: Maximum transactions to retain (FIFO sliding buffer).
            max_alerts: Maximum alerts to retain.

        Returns:
            Tuple[Dict[str, Any], Optional[Dict[str, Any]]]: (Processed record, Alert if created).
        """
        txn_record, alert = self.process_transaction(raw_txn)

        # Ingest to front of history for latest-first viewing
        history.insert(0, txn_record)
        if len(history) > max_history:
            history.pop()

        if alert is not None:
            alerts.insert(0, alert)
            if len(alerts) > max_alerts:
                alerts.pop()

        return txn_record, alert

    def mark_alert_reviewed(
        self,
        alerts: List[Dict[str, Any]],
        alert_id: str,
        reviewed: bool = True,
        notes: str = ""
    ) -> bool:
        """
        Update the review status and notes for a specific alert.

        Args:
            alerts: List of alert dictionaries.
            alert_id: ID of the alert to modify.
            reviewed: Target review status.
            notes: Optional triage remarks.

        Returns:
            bool: True if alert found and updated, False otherwise.
        """
        for alt in alerts:
            if alt.get("alert_id") == alert_id:
                alt["reviewed"] = reviewed
                alt["reviewed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if reviewed else None
                if notes:
                    alt["review_notes"] = notes
                return True
        return False

    def filter_transactions(
        self,
        history: List[Dict[str, Any]],
        risk_filter: str = "ALL",
        search_query: str = ""
    ) -> List[Dict[str, Any]]:
        """
        Filter transactions by risk tier and text search.

        Args:
            history: List of processed transaction records.
            risk_filter: 'ALL', 'HIGH RISK'/'HIGH', 'SUSPICIOUS'/'MEDIUM', or 'SAFE'/'LOW'.
            search_query: Substring to match across ID, receiver, or UPI ID.

        Returns:
            List[Dict[str, Any]]: Filtered transaction subset.
        """
        rf = risk_filter.upper().strip()
        sq = search_query.lower().strip()

        filtered = []
        for txn in history:
            cat = str(txn.get("risk_category", "")).upper()

            # Risk tier matching
            if rf == "ALL":
                pass
            elif rf in ("HIGH", "HIGH RISK") and "HIGH" in cat:
                pass
            elif rf in ("MEDIUM", "SUSPICIOUS", "MEDIUM RISK") and ("MEDIUM" in cat or "SUSPICIOUS" in cat):
                pass
            elif rf in ("LOW", "SAFE", "LOW RISK") and ("LOW" in cat or "SAFE" in cat):
                pass
            else:
                continue

            # Text query matching
            if sq:
                match_id = sq in str(txn.get("transaction_id", "")).lower()
                match_name = sq in str(txn.get("receiver_name", "")).lower()
                match_vpa = sq in str(txn.get("receiver_upi_id", "")).lower()
                if not (match_id or match_name or match_vpa):
                    continue

            filtered.append(txn)

        return filtered

    def filter_alerts(
        self,
        alerts: List[Dict[str, Any]],
        severity_filter: str = "ALL",
        review_filter: str = "ALL"
    ) -> List[Dict[str, Any]]:
        """
        Filter security alerts by severity and review status.

        Args:
            alerts: List of alert dictionaries.
            severity_filter: 'ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'.
            review_filter: 'ALL', 'UNREVIEWED', 'REVIEWED'.

        Returns:
            List[Dict[str, Any]]: Filtered alerts.
        """
        sf = severity_filter.upper().strip()
        rf = review_filter.upper().strip()

        filtered = []
        for alt in alerts:
            # Severity check
            if sf != "ALL" and str(alt.get("severity", "")).upper() != sf:
                continue

            # Review status check
            is_reviewed = bool(alt.get("reviewed", False))
            if rf == "UNREVIEWED" and is_reviewed:
                continue
            elif rf == "REVIEWED" and not is_reviewed:
                continue

            filtered.append(alt)

        return filtered

    def get_monitoring_summary(
        self,
        history: List[Dict[str, Any]],
        alerts: List[Dict[str, Any]],
        status: str = "PAUSED"
    ) -> Dict[str, Any]:
        """
        Calculate aggregate summary statistics for the monitoring dashboard.

        Args:
            history: List of processed transaction records.
            alerts: List of generated alerts.
            status: Current monitoring engine state ('RUNNING' or 'PAUSED').

        Returns:
            Dict[str, Any]: Aggregate KPIs.
        """
        total_monitored = len(history)
        high_risk_count = sum(1 for t in history if "HIGH" in str(t.get("risk_category", "")).upper())
        medium_risk_count = sum(
            1 for t in history if "MEDIUM" in str(t.get("risk_category", "")).upper() or "SUSPICIOUS" in str(t.get("risk_category", "")).upper()
        )
        low_risk_count = sum(
            1 for t in history if "LOW" in str(t.get("risk_category", "")).upper() or "SAFE" in str(t.get("risk_category", "")).upper()
        )

        total_alerts = len(alerts)
        unreviewed_alerts = sum(1 for a in alerts if not a.get("reviewed", False))

        avg_fraud_prob = (
            sum(float(t.get("fraud_probability", 0.0)) for t in history) / total_monitored
            if total_monitored > 0 else 0.0
        )

        last_timestamp = history[0].get("timestamp") if history else None

        return {
            "status": status.upper(),
            "total_monitored": total_monitored,
            "high_risk_count": high_risk_count,
            "medium_risk_count": medium_risk_count,
            "low_risk_count": low_risk_count,
            "total_alerts": total_alerts,
            "unreviewed_alerts": unreviewed_alerts,
            "avg_fraud_probability": round(avg_fraud_prob, 4),
            "last_analysis_timestamp": last_timestamp
        }
