"""
UPI Payment Simulator Service.
Provides business logic, input validation, and risk orchestration for the interactive payment simulator.
Decoupled from Streamlit UI rendering to facilitate automated testing.
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
import re

from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer

VALID_UPI_PATTERN = re.compile(r"^[\w\.\-]+@[\w\-]+$")


class UPISimulatorService:
    """Service to handle UPI transaction simulation workflows."""

    def __init__(
        self,
        fraud_detector: Optional[UPIFraudDetector] = None,
        message_analyzer: Optional[MessageAnalyzer] = None
    ):
        """
        Initialize the simulator with references to existing detection engines.

        Args:
            fraud_detector: Instance of fitted UPIFraudDetector.
            message_analyzer: Instance of fitted MessageAnalyzer.
        """
        self.detector = fraud_detector or UPIFraudDetector()
        self.message_analyzer = message_analyzer or MessageAnalyzer()

    def validate_payment_inputs(self, raw_input: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and sanitize user inputs for a simulated UPI payment.

        Args:
            raw_input (Dict[str, Any]): Raw user inputs.

        Returns:
            Dict[str, Any]: Sanitized dictionary.

        Raises:
            ValueError: If inputs violate payment formats or domain bounds.
        """
        # 1. Receiver Name
        name = str(raw_input.get("receiver_name", "")).strip()
        if not name:
            raise ValueError("Receiver Name is required and cannot be empty.")

        # 2. Receiver UPI ID (Check for fictional example format)
        upi_id = str(raw_input.get("receiver_upi_id", "")).strip().lower()
        if not upi_id or not VALID_UPI_PATTERN.match(upi_id):
            raise ValueError(
                f"Invalid UPI ID format: '{upi_id}'. Expected format like 'username@bank' (e.g. merchant@okhdfcbank)."
            )

        # 3. Transaction Amount
        try:
            amount = float(raw_input.get("transaction_amount", 0.0))
        except (ValueError, TypeError) as e:
            raise ValueError("Transaction amount must be a valid numeric value.") from e

        if amount <= 0.0:
            raise ValueError(f"Transaction amount must be strictly greater than ₹0.00 (got: ₹{amount:.2f}).")

        if amount > 1000000.0:
            raise ValueError("Transaction amount exceeds standard single UPI transfer ceiling of ₹10,00,000.")

        # 4. Transaction Type
        tx_type = str(raw_input.get("transaction_type", "P2P")).upper().strip()
        if tx_type not in {"P2P", "P2M", "COLLECT_REQUEST"}:
            raise ValueError(f"Unsupported transaction rail: '{tx_type}'. Must be P2P, P2M, or COLLECT_REQUEST.")

        # 5. Temporal Hour
        try:
            hour = int(raw_input.get("transaction_hour", 12))
            if not (0 <= hour <= 23):
                raise ValueError("Transaction hour must be between 0 and 23.")
        except (ValueError, TypeError) as e:
            raise ValueError("Invalid transaction hour.") from e

        # 6. Binary Flags & Velocity Counters
        is_new_receiver = 1 if bool(raw_input.get("is_new_receiver", False)) else 0
        device_change = 1 if bool(raw_input.get("device_change", False)) else 0
        location_mismatch = 1 if bool(raw_input.get("location_mismatch", False)) else 0
        failed_attempts = max(0, int(raw_input.get("failed_attempts", 0)))
        sender_tx_count = max(0, int(raw_input.get("sender_transaction_count", 3)))
        receiver_age_days = max(0, int(raw_input.get("receiver_age_days", 180)))

        # 7. Optional Message / Remark
        message_text = str(raw_input.get("payment_message", "")).strip()

        return {
            "receiver_name": name,
            "receiver_upi_id": upi_id,
            "transaction_amount": amount,
            "transaction_type": tx_type,
            "transaction_hour": hour,
            "is_new_receiver": is_new_receiver,
            "device_change": device_change,
            "location_mismatch": location_mismatch,
            "failed_attempts": failed_attempts,
            "sender_transaction_count": sender_tx_count,
            "receiver_age_days": receiver_age_days,
            "payment_message": message_text
        }

    def analyze_simulation(self, raw_input: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate full transaction risk by fusing tabular telemetry and NLP message analysis.

        Args:
            raw_input (Dict[str, Any]): User-provided simulation parameters.

        Returns:
            Dict[str, Any]: Comprehensive pre-transaction risk advisory assessment.
        """
        validated = self.validate_payment_inputs(raw_input)

        # 1. NLP Scam Message Analysis (if message text provided)
        message_analysis = None
        suspicious_message_flag = 0

        if validated["payment_message"]:
            message_analysis = self.message_analyzer.analyze_message(validated["payment_message"])
            if message_analysis.get("is_scam", False) or message_analysis.get("scam_probability", 0.0) >= 0.30:
                suspicious_message_flag = 1

        # 2. Build Tabular Input for UPIFraudDetector
        tabular_input = {
            "transaction_amount": validated["transaction_amount"],
            "transaction_type": validated["transaction_type"],
            "transaction_hour": validated["transaction_hour"],
            "sender_transaction_count": validated["sender_transaction_count"],
            "receiver_age_days": validated["receiver_age_days"],
            "is_new_receiver": validated["is_new_receiver"],
            "location_mismatch": validated["location_mismatch"],
            "failed_attempts": validated["failed_attempts"],
            "device_change": validated["device_change"],
            "suspicious_message": suspicious_message_flag
        }

        # 3. Model Inference via existing engine
        detector_result = self.detector.predict_transaction(tabular_input)

        # 4. Fuse Multi-Signal Risk Assessment
        fraud_prob = detector_result["prediction"]["fraud_probability"]
        risk_cat = detector_result["risk_assessment"]["risk_category"]
        risk_score = detector_result["risk_assessment"]["risk_score"]
        domain_override = detector_result["risk_assessment"]["domain_override_applied"]

        # Escalate if NLP model flagged critical PIN theft or Trojan lures
        if message_analysis and message_analysis.get("domain_override_triggered", False):
            domain_override = True
            risk_cat = "HIGH RISK"
            risk_score = max(95.0, risk_score)
            fraud_prob = max(0.95, fraud_prob)

        # Aggregate Warning Indicators
        indicators = list(detector_result["risk_explanations"])
        if message_analysis and message_analysis.get("reasons"):
            for r in message_analysis["reasons"]:
                if r not in indicators and "No social engineering" not in r:
                    indicators.append(f"Message Analysis: {r}")

        # Tailored Warning Banner Text
        if "HIGH" in str(risk_cat).upper():
            banner_warning = (
                "WARNING: This transaction shows multiple suspicious indicators. "
                "Do not proceed until you independently verify the receiver."
            )
        elif "MEDIUM" in str(risk_cat).upper() or "SUSPICIOUS" in str(risk_cat).upper():
            banner_warning = (
                "CAUTION: Anomalous parameters detected. We strongly recommend independent "
                "verification of the beneficiary before proceeding."
            )
        else:
            banner_warning = (
                "ROUTINE PROFILE: No major warning indicators were detected. "
                "Please note that AI risk screening cannot guarantee absolute safety."
            )

        sim_ref = f"SIM-UPI-{datetime.now().strftime('%Y%m%d%H%M%S')}-{int(validated['transaction_amount'])}"

        return {
            "simulation_id": sim_ref,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "receiver_name": validated["receiver_name"],
            "receiver_upi_id": validated["receiver_upi_id"],
            "transaction_amount": validated["transaction_amount"],
            "transaction_type": validated["transaction_type"],
            "fraud_probability": round(fraud_prob, 4),
            "risk_category": risk_cat,
            "risk_score": round(risk_score, 1),
            "domain_override": domain_override,
            "banner_warning": banner_warning,
            "suspicious_indicators": indicators,
            "recommended_action": detector_result["risk_assessment"]["recommended_action"],
            "message_analysis": message_analysis,
            "detector_raw_output": detector_result
        }

    def create_history_record(
        self,
        assessment: Dict[str, Any],
        user_decision: str
    ) -> Dict[str, Any]:
        """
        Build an audit log entry suitable for the transaction history log.

        Args:
            assessment: Result from analyze_simulation.
            user_decision: 'Cancelled' or 'Simulated Payment'.

        Returns:
            Dict[str, Any]: Formatted history dictionary.
        """
        decision_label = "Cancelled" if "cancel" in user_decision.lower() else "Simulated Payment"

        return {
            "reference_id": assessment["simulation_id"],
            "timestamp": assessment["timestamp"],
            "receiver_name": assessment["receiver_name"],
            "receiver_upi_id": assessment["receiver_upi_id"],
            "amount": f"₹{assessment['transaction_amount']:,.2f}",
            "transaction_type": assessment["transaction_type"],
            "fraud_probability": f"{assessment['fraud_probability']*100:.2f}%",
            "risk_category": assessment["risk_category"],
            "risk_score": assessment["risk_score"],
            "user_decision": decision_label,
            "domain_override": assessment["domain_override"],
            "warning_indicators": assessment["suspicious_indicators"],
            "recommendation": assessment["recommended_action"]
        }

