"""
Main UPI Fraud Detection Engine.

Integrates feature engineering transformations, trained machine learning model inference,
decision threshold logic, and natural language risk explanations for pre-payment intervention.
Designed to be API-ready, stateless, and fully decoupled from UI layers.
"""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import json
import joblib
import numpy as np
import pandas as pd

from src.features.feature_engineering import UPIFeatureEngineer
from src.services.risk_scoring import RiskScoringService
from src.explainability.shap_explainer import UPIExplainer

BASE_DIR = Path(os.environ.get("UPI_BASE_DIR", Path(__file__).resolve().parent.parent.parent))
MODELS_DIR = Path(os.environ.get("UPI_MODELS_DIR", BASE_DIR / "artifacts" / "models"))
ARTIFACTS_DIR = Path(os.environ.get("UPI_ARTIFACTS_DIR", BASE_DIR / "artifacts"))

DEFAULT_MODEL_PATH = MODELS_DIR / "best_model.joblib"
DEFAULT_METADATA_PATH = MODELS_DIR / "model_metadata.json"
DEFAULT_ENGINEER_PATH = ARTIFACTS_DIR / "feature_engineering.joblib"

VALID_TRANSACTION_TYPES = {"P2P", "P2M", "COLLECT_REQUEST"}


class UPIFraudDetector:
    """
    Production-grade inference engine for evaluating pending UPI transactions.
    """

    def __init__(
        self,
        model_path: Path = DEFAULT_MODEL_PATH,
        metadata_path: Path = DEFAULT_METADATA_PATH,
        feature_engineer_path: Path = DEFAULT_ENGINEER_PATH,
        risk_service: Optional[RiskScoringService] = None
    ):
        """
        Initialize the fraud detection engine by loading fitted model and transformers.

        Args:
            model_path (Path): Path to serialized champion model.
            metadata_path (Path): Path to model metadata JSON.
            feature_engineer_path (Path): Path to fitted UPIFeatureEngineer artifact.
            risk_service (Optional[RiskScoringService]): Custom risk scoring service.
        """
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path)
        self.feature_engineer_path = Path(feature_engineer_path)

        # 1. Load Model
        if not self.model_path.exists():
            raise FileNotFoundError(f"[ERROR] Trained model missing at: {self.model_path}")
        self.model = joblib.load(self.model_path)

        # 2. Load Metadata
        if not self.metadata_path.exists():
            raise FileNotFoundError(f"[ERROR] Model metadata missing at: {self.metadata_path}")
        with open(self.metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        # 3. Load Feature Engineer
        if not self.feature_engineer_path.exists():
            raise FileNotFoundError(f"[ERROR] Feature engineer artifact missing at: {self.feature_engineer_path}")
        self.feature_engineer: UPIFeatureEngineer = joblib.load(self.feature_engineer_path)

        # 4. Extract Configuration
        self.expected_features: List[str] = self.metadata.get("features", [])
        self.classification_threshold: float = float(self.metadata.get("optimal_threshold", 0.30))

        # 5. Initialize Risk Scoring Service (uses optimal threshold as boundary for medium risk)
        self.risk_service = risk_service or RiskScoringService(
            medium_risk_threshold=self.classification_threshold,
            high_risk_threshold=0.70
        )

        # 6. Initialize Explainable AI Engine
        self.explainer = UPIExplainer(
            model=self.model,
            feature_names=self.expected_features
        )

    def validate_transaction_input(self, txn: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and sanitize incoming raw transaction parameters.

        Args:
            txn (Dict[str, Any]): Input dictionary of transaction details.

        Returns:
            Dict[str, Any]: Sanitized and validated transaction dictionary.

        Raises:
            ValueError: If any field is missing, invalid, or out of acceptable bounds.
        """
        required_fields = [
            "transaction_amount",
            "transaction_type",
            "transaction_hour",
            "sender_transaction_count",
            "receiver_age_days",
            "is_new_receiver",
            "location_mismatch",
            "failed_attempts",
            "device_change",
            "suspicious_message"
        ]

        for field in required_fields:
            if field not in txn or txn[field] is None:
                raise ValueError(f"Missing required transaction field: '{field}'")

        # Amount validation
        try:
            amount = float(txn["transaction_amount"])
        except (ValueError, TypeError) as e:
            raise ValueError(f"Transaction amount must be a valid number (got: '{txn['transaction_amount']}')") from e

        if amount <= 0:
            raise ValueError(f"Transaction amount must be strictly positive (got: {amount})")

        # Transaction type validation
        tx_type = str(txn["transaction_type"]).upper().strip()
        if tx_type not in VALID_TRANSACTION_TYPES:
            raise ValueError(
                f"Unsupported transaction_type: '{tx_type}'. Must be one of: {VALID_TRANSACTION_TYPES}"
            )

        # Hour validation
        try:
            hour = int(txn["transaction_hour"])
            if not (0 <= hour <= 23):
                raise ValueError(f"Transaction hour must be between 0 and 23 (got: {hour})")
        except (ValueError, TypeError) as e:
            raise ValueError(f"Invalid transaction hour: {txn['transaction_hour']}") from e

        # Velocity validation
        sender_tx_count = max(0, int(txn["sender_transaction_count"]))
        receiver_age = max(0, int(txn["receiver_age_days"]))
        failed_attempts = max(0, int(txn["failed_attempts"]))

        # Binary flag validations
        for b_field in ["is_new_receiver", "location_mismatch", "device_change", "suspicious_message"]:
            val = int(txn[b_field])
            if val not in (0, 1):
                raise ValueError(f"Binary flag '{b_field}' must be 0 or 1 (got: {val})")

        return {
            "transaction_amount": amount,
            "transaction_type": tx_type,
            "transaction_hour": hour,
            "sender_transaction_count": sender_tx_count,
            "receiver_age_days": receiver_age,
            "is_new_receiver": int(txn["is_new_receiver"]),
            "location_mismatch": int(txn["location_mismatch"]),
            "failed_attempts": failed_attempts,
            "device_change": int(txn["device_change"]),
            "suspicious_message": int(txn["suspicious_message"])
        }

    def generate_risk_explanations(
        self, validated_txn: Dict[str, Any], engineered_features: pd.DataFrame
    ) -> List[str]:
        """
        Generate human-understandable, non-speculative explanations for active risk indicators.

        Args:
            validated_txn (Dict[str, Any]): Validated raw inputs.
            engineered_features (pd.DataFrame): Transformed feature row.

        Returns:
            List[str]: Explanations of factors present in this transaction.
        """
        explanations = []

        # 1. Inbound Collect Request
        if validated_txn["transaction_type"] == "COLLECT_REQUEST":
            explanations.append(
                "Inbound Collect Request received: You NEVER need to enter a UPI PIN to receive money or refunds."
            )

        # 2. Suspicious Payment Message / Lure Text
        if validated_txn["suspicious_message"] == 1:
            explanations.append(
                "Suspicious payment message: The payment note or accompanying communication contains scam triggers."
            )

        # 3. New Beneficiary
        if validated_txn["is_new_receiver"] == 1:
            explanations.append(
                "First-time transfer: You have no prior verified payment history with this recipient VPA."
            )

        # 4. Unusually High Amount
        if engineered_features.get("high_amount_flag", [0])[0] == 1:
            amount = validated_txn["transaction_amount"]
            thresh = self.feature_engineer.high_amount_threshold_ or 3335.20
            explanations.append(
                f"Unusually high transaction amount (Rs {amount:,.2f} exceeds the typical baseline threshold of Rs {thresh:,.2f})."
            )

        # 5. Young Receiver Account (Mule Account Signal)
        if engineered_features.get("receiver_risk", [0])[0] == 1:
            age = validated_txn["receiver_age_days"]
            explanations.append(
                f"Recipient VPA is recently created ({age} days old; common characteristic of disposable mule accounts)."
            )

        # 6. Late-Night Transfer Window
        if engineered_features.get("night_transaction", [0])[0] == 1:
            hour = validated_txn["transaction_hour"]
            explanations.append(
                f"Transaction initiated during unusual off-peak hours ({hour:02d}:00), when user alertness is often compromised."
            )

        # 7. Device Change
        if validated_txn["device_change"] == 1:
            explanations.append(
                "Device alteration detected: Transfer initiated from a newly registered device or recently swapped SIM."
            )

        # 8. Location Mismatch
        if validated_txn["location_mismatch"] == 1:
            explanations.append(
                "Location anomaly: Network or geolocation deviates from your primary geographic cluster."
            )

        # 9. Failed Attempts
        if validated_txn["failed_attempts"] >= 2:
            fails = validated_txn["failed_attempts"]
            explanations.append(
                f"Authentication distress: {fails} repeated failed PIN/auth attempts detected in recent session."
            )

        # 10. High Velocity Burst
        if engineered_features.get("transaction_frequency_risk", [0])[0] == 1:
            explanations.append(
                "High velocity activity: Unusually frequent payments initiated from this account in the past 24 hours."
            )

        if not explanations:
            explanations.append("Transaction fits standard routine profile. No anomalous risk indicators identified.")

        return explanations

    def predict_transaction(self, raw_txn: Dict[str, Any]) -> Dict[str, Any]:
        """
        Perform end-to-end evaluation of a pending UPI payment.

        Args:
            raw_txn (Dict[str, Any]): Raw input dictionary.

        Returns:
            Dict[str, Any]: Complete fraud intelligence assessment (JSON-ready).
        """
        # 1. Validation
        validated = self.validate_transaction_input(raw_txn)

        # 2. Feature Engineering Transformation
        df_input = pd.DataFrame([validated])
        df_engineered = self.feature_engineer.transform(df_input)

        # Ensure exact column ordering as used during training
        if self.expected_features:
            df_model_input = df_engineered[self.expected_features]
        else:
            df_model_input = df_engineered

        # 3. Model Inference
        probs = self.model.predict_proba(df_model_input)[0]
        prob_legit = float(probs[0])
        prob_fraud = float(probs[1])

        # Binary decision using trained optimal threshold (0.30)
        predicted_class = int(prob_fraud >= self.classification_threshold)

        # 4. Intelligent Risk Scoring & Tiers
        is_collect = (validated["transaction_type"] == "COLLECT_REQUEST")
        has_suspicious_msg = (validated["suspicious_message"] == 1)

        risk_assessment = self.risk_service.calculate_risk(
            fraud_probability=prob_fraud,
            is_collect_request=is_collect,
            has_suspicious_message=has_suspicious_msg
        )

        # 5. Natural Language Risk Explanations
        risk_explanations = self.generate_risk_explanations(validated, df_engineered)

        # 6. Compute Local SHAP Attributions
        explanation_data = self.explainer.explain_local(df_model_input)

        return {
            "transaction_input": validated,
            "prediction": {
                "fraud_probability": round(prob_fraud, 4),
                "legitimate_probability": round(prob_legit, 4),
                "classification_threshold": self.classification_threshold,
                "predicted_class": predicted_class,
                "predicted_label": "FRAUD" if predicted_class == 1 else "LEGITIMATE"
            },
            "risk_assessment": {
                "risk_score": risk_assessment["risk_score"],
                "risk_category": risk_assessment["risk_category"],
                "color_badge": risk_assessment["color_badge"],
                "alert_header": risk_assessment["alert_header"],
                "recommended_action": risk_assessment["recommended_action"],
                "domain_override_applied": risk_assessment["domain_override_applied"]
            },
            "risk_explanations": risk_explanations,
            "factors_increasing_risk": explanation_data["factors_increasing_risk"],
            "factors_decreasing_risk": explanation_data["factors_decreasing_risk"],
            "human_readable_explanation": " | ".join(risk_explanations),
            "shap_attribution": explanation_data["feature_attributions"],
            "explainer_engine": explanation_data["engine_used"],
            "system_disclaimer": risk_assessment["disclaimer"]
        }
