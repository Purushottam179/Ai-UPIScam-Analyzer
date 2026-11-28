"""
Risk Scoring and Advisory Recommendation Service for UPI Fraud Prevention.

Maps raw machine learning probabilities into user-centric risk tiers:
- LOW RISK: Normal transaction characteristics; proceed with standard verification.
- MEDIUM RISK: Anomalies present; cognitive cool-down and secondary verification required.
- HIGH RISK: Severe fraud probability or critical domain rule violation; do NOT authorize.

Includes clear, non-alarmist consumer advisories without claiming to directly block payments.
"""

from typing import Dict, Any, List


class RiskScoringService:
    """
    Intelligent risk scoring service that converts raw model probabilities
    into actionable risk tiers, risk scores (0-100), and defensive recommendations.
    """

    def __init__(
        self,
        medium_risk_threshold: float = 0.30,
        high_risk_threshold: float = 0.70
    ):
        """
        Initialize the risk scoring service with configurable probability boundaries.

        Args:
            medium_risk_threshold (float): Cutoff between LOW and MEDIUM risk (default: 0.30).
            high_risk_threshold (float): Cutoff between MEDIUM and HIGH risk (default: 0.70).
        """
        if not (0.0 < medium_risk_threshold < high_risk_threshold < 1.0):
            raise ValueError("Thresholds must satisfy: 0.0 < medium_threshold < high_threshold < 1.0")

        self.medium_risk_threshold = medium_risk_threshold
        self.high_risk_threshold = high_risk_threshold

    def calculate_risk(
        self,
        fraud_probability: float,
        is_collect_request: bool = False,
        has_suspicious_message: bool = False
    ) -> Dict[str, Any]:
        """
        Calculate overall risk rating, category, and actionable advice from model probability.

        Critical Domain Safety Safeguard:
        - If transaction is an inbound Collect Request AND accompanied by a suspicious lure message,
          it automatically elevates to HIGH RISK to prevent classic UPI PIN phishing.

        Args:
            fraud_probability (float): Raw model probability (0.0 to 1.0).
            is_collect_request (bool): Whether transaction is an inbound collect request.
            has_suspicious_message (bool): Whether payment note contains scam keywords.

        Returns:
            Dict[str, Any]: Risk tier, composite score, color, advisory, and domain override flag.
        """
        fraud_prob = max(0.0, min(1.0, float(fraud_probability)))
        override_triggered = False

        # Domain Override Rule: Collect Request + Suspicious Note
        if is_collect_request and has_suspicious_message:
            fraud_prob = max(fraud_prob, 0.95)
            override_triggered = True

        # Normalized Risk Score (0.0 to 100.0)
        risk_score = round(fraud_prob * 100.0, 1)

        # Categorization
        if fraud_prob < self.medium_risk_threshold:
            risk_category = "LOW RISK"
            color_badge = "green"
            advisory = "Proceed only after verifying recipient details and payment amount."
            alert_header = "Standard Transaction"
        elif fraud_prob < self.high_risk_threshold:
            risk_category = "MEDIUM RISK"
            color_badge = "yellow"
            advisory = (
                "Pause and independently verify the recipient before paying. "
                "Ensure this is an intended, familiar transfer."
            )
            alert_header = "Suspicious Transaction Pattern"
        else:
            risk_category = "HIGH RISK"
            color_badge = "red"
            advisory = (
                "CRITICAL ADVISORY: Do not proceed until the recipient and payment request "
                "have been independently verified. Never share your UPI PIN or OTP. "
                "Remember: Entering your UPI PIN will DEDUCT money from your account."
            )
            alert_header = "High Risk Scam Alert"

        return {
            "fraud_probability": round(fraud_probability, 4),
            "effective_probability": round(fraud_prob, 4),
            "risk_score": risk_score,
            "risk_category": risk_category,
            "color_badge": color_badge,
            "alert_header": alert_header,
            "recommended_action": advisory,
            "domain_override_applied": override_triggered,
            "disclaimer": (
                "Notice: This advisory system provides pre-payment risk intelligence. "
                "It does not directly block or execute bank-level UPI transfers."
            )
        }

    def compute_risk(
        self,
        tabular_prob: float = 0.0,
        nlp_prob: float = 0.0,
        is_collect_request: bool = False,
        has_lure_keywords: bool = False
    ) -> Dict[str, Any]:
        """Backward-compatible wrapper for multi-signal fusion testing."""
        combined_prob = max(tabular_prob, nlp_prob)
        res = self.calculate_risk(
            fraud_probability=combined_prob,
            is_collect_request=is_collect_request,
            has_suspicious_message=has_lure_keywords
        )
        return {
            "risk_score": round(res["risk_score"] / 100.0, 4),
            "risk_tier": res["risk_category"],
            "color": res["color_badge"],
            "advisory": res["recommended_action"],
            "domain_override_triggered": res["domain_override_applied"]
        }
