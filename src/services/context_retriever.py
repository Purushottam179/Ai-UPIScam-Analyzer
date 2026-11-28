"""
Context Retriever for AI Fraud Intelligence Assistant.

Aggregates real-time forensic telemetry, model metadata, historical transaction logs,
investigation case files from SQLite, and domain scam catalogs into structured
context payloads for grounded natural-language responses.
"""

from typing import Dict, Any, List, Optional
from pathlib import Path
import json

from src.services.case_database import CaseDatabase
from src.services.scenarios import SCENARIOS_CATALOG

BASE_DIR = Path(__file__).resolve().parent.parent.parent
METADATA_PATH = BASE_DIR / "artifacts" / "models" / "model_metadata.json"


class ContextRetriever:
    """Retrieves and packages domain context from active application modules."""

    def __init__(self, db: Optional[CaseDatabase] = None):
        """
        Initialize retriever with optional custom database instance.

        Args:
            db (Optional[CaseDatabase]): CaseDatabase instance.
        """
        self.db = db or CaseDatabase()
        self._model_metadata = self._load_model_metadata()

    def _load_model_metadata(self) -> Dict[str, Any]:
        """Load fitted model performance metadata if present."""
        if METADATA_PATH.exists():
            try:
                with open(METADATA_PATH, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "selected_champion_model": "Gradient Boosting",
            "optimal_threshold": 0.30,
            "optimal_evaluation_metrics": {
                "accuracy": 0.9686,
                "recall": 0.8426,
                "precision": 0.9620,
                "pr_auc": 0.8985
            }
        }

    def get_model_context(self) -> Dict[str, Any]:
        """Return model architecture, threshold, and benchmark metrics."""
        return self._model_metadata

    def get_transaction_context(self, txn: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """
        Extract clean, normalized forensic telemetry from a transaction dictionary.

        Args:
            txn: Transaction dictionary.

        Returns:
            Optional[Dict[str, Any]]: Normalized context or None if no transaction provided.
        """
        if not txn:
            return None

        # Extract transaction ID
        txid = str(txn.get("transaction_id", txn.get("reference_id", "UNKNOWN-TXN")))
        amount = float(txn.get("transaction_amount", txn.get("amount", 0.0)))
        rail = str(txn.get("transaction_type", "P2P"))
        payee = str(txn.get("receiver_name", "Unknown Payee"))
        vpa = str(txn.get("receiver_upi_id", "unknown@upi"))

        # ML Risk evaluation
        prob = float(txn.get("fraud_probability", txn.get("prediction", {}).get("fraud_probability", 0.0)))
        risk_cat = str(txn.get("risk_category", txn.get("risk_assessment", {}).get("risk_category", "LOW RISK")))
        risk_score = float(txn.get("risk_score", txn.get("risk_assessment", {}).get("risk_score", prob * 100.0)))

        # Explanations & Patterns
        patterns = list(txn.get("detected_patterns", []))
        exps = list(txn.get("risk_explanations", txn.get("model_explanation", [])))
        shap_factors = list(txn.get("factors_increasing_risk", []))

        return {
            "transaction_id": txid,
            "amount": amount,
            "amount_formatted": f"₹{amount:,.2f}",
            "channel": rail,
            "receiver_name": payee,
            "receiver_vpa": vpa,
            "fraud_probability": prob,
            "fraud_prob_pct": f"{prob:.1%}",
            "risk_category": risk_cat,
            "risk_score": risk_score,
            "detected_patterns": patterns,
            "explanations": exps,
            "shap_factors": shap_factors,
            "raw_input": txn.get("raw_input", {})
        }

    def get_latest_high_risk_transaction(self, history: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Find the most recent high-risk or suspicious transaction in a list."""
        if not history:
            return None

        for t in history:
            prob = float(t.get("fraud_probability", t.get("prediction", {}).get("fraud_probability", 0.0)))
            cat = str(t.get("risk_category", "")).upper()
            if "HIGH" in cat or "SUSPICIOUS" in cat or prob >= 0.30:
                return self.get_transaction_context(t)

        # Fallback to the latest record if no high risk found
        return self.get_transaction_context(history[0])

    def get_case_context(self, case_id: Optional[str] = None, case_data: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Retrieve structured case file from SQLite by ID or parse provided case dict.

        Args:
            case_id: Target Case ID.
            case_data: Optional pre-loaded case record.

        Returns:
            Optional[Dict[str, Any]]: Comprehensive case context.
        """
        c = case_data or (self.db.get_case(case_id) if case_id else None)
        if not c:
            return None

        cid = c["case_id"]
        notes = self.db.get_notes(cid)
        timeline = self.db.get_timeline(cid)

        return {
            "case_id": cid,
            "transaction_id": c.get("transaction_id"),
            "status": c.get("status"),
            "priority": c.get("priority"),
            "assigned_investigator": c.get("assigned_investigator"),
            "created_at": c.get("created_at"),
            "updated_at": c.get("updated_at"),
            "resolution_timestamp": c.get("resolution_timestamp"),
            "amount_formatted": f"₹{c.get('transaction_amount', 0.0):,.2f}",
            "receiver_name": c.get("receiver_name"),
            "receiver_upi_id": c.get("receiver_upi_id"),
            "fraud_probability": c.get("fraud_probability", 0.0),
            "fraud_prob_pct": f"{c.get('fraud_probability', 0.0):.1%}",
            "risk_category": c.get("risk_category"),
            "findings": c.get("findings"),
            "detected_patterns": c.get("detected_patterns", []),
            "recommendations": c.get("recommendations", []),
            "notes_count": len(notes),
            "latest_note": notes[-1]["note_text"] if notes else None,
            "all_notes": notes,
            "timeline": timeline
        }

    def get_investigation_cases_summary(self) -> Dict[str, Any]:
        """Retrieve high-level overview of investigation cases in the SQLite database."""
        counts = self.db.get_case_counts()
        recent_open = self.db.list_cases(status="Open")[:3]
        recent_under_inv = self.db.list_cases(status="Under Investigation")[:3]

        return {
            "counts": counts,
            "recent_open": [
                {
                    "case_id": c["case_id"],
                    "tx_id": c["transaction_id"],
                    "priority": c["priority"],
                    "amount": f"₹{c['transaction_amount']:,.2f}",
                    "receiver": c["receiver_name"]
                }
                for c in recent_open
            ],
            "recent_under_investigation": [
                {
                    "case_id": c["case_id"],
                    "tx_id": c["transaction_id"],
                    "priority": c["priority"],
                    "amount": f"₹{c['transaction_amount']:,.2f}",
                    "receiver": c["receiver_name"]
                }
                for c in recent_under_inv
            ]
        }

    def search_educational_scam_topic(self, user_query: str) -> Optional[Dict[str, Any]]:
        """
        Search curated threat scenarios for topics matching keywords in the query.

        Args:
            user_query: User question or phrase.

        Returns:
            Optional[Dict[str, Any]]: Matching scenario record or None.
        """
        q = user_query.lower()
        keyword_mappings = {
            "kyc": "Fake KYC Update Scam",
            "electric": "Electricity Bill Payment Scam",
            "bill": "Electricity Bill Payment Scam",
            "power": "Electricity Bill Payment Scam",
            "qr": "QR Code Payment Scam",
            "scanner": "QR Code Payment Scam",
            "customer care": "Fake Customer Care Scam",
            "helpline": "Fake Customer Care Scam",
            "support": "Fake Customer Care Scam",
            "lottery": "Lottery and Prize Scam",
            "kbc": "Lottery and Prize Scam",
            "prize": "Lottery and Prize Scam",
            "cashback": "Cashback and Reward Scam",
            "reward": "Cashback and Reward Scam",
            "police": "Fake Police or Government Authority Scam",
            "cbi": "Fake Police or Government Authority Scam",
            "arrest": "Fake Police or Government Authority Scam",
            "remote": "Remote Access Application Scam",
            "anydesk": "Remote Access Application Scam",
            "teamviewer": "Remote Access Application Scam",
            "collect": "UPI Collect Request Scam",
            "link": "Suspicious Payment Link Scam"
        }

        matched_name = None
        for kw, name in keyword_mappings.items():
            if kw in q:
                matched_name = name
                break

        if matched_name:
            for sc in SCENARIOS_CATALOG:
                if sc["name"].lower() == matched_name.lower():
                    return sc

        return None

