"""
Fraud Investigation Case Manager.

Provides business logic for automated case ingestion, priority grading,
investigation recommendation synthesis, audit timeline tracking, and case lifecycle management.
Decoupled from UI rendering to facilitate automated testing.
"""

from typing import Dict, Any, List, Optional, Tuple, Union
from datetime import datetime
import json
import re

from src.services.case_database import CaseDatabase

VALID_STATUSES = {"Open", "Under Investigation", "Resolved", "Closed"}
VALID_PRIORITIES = {"Critical", "High", "Medium", "Low"}


class FraudCaseManager:
    """Manages the full lifecycle of fraud investigation cases."""

    def __init__(self, db: Optional[CaseDatabase] = None):
        """
        Initialize the case manager with database persistence.

        Args:
            db (Optional[CaseDatabase]): CaseDatabase instance or None (uses default).
        """
        self.db = db or CaseDatabase()

    def generate_next_case_id(self) -> str:
        """
        Generate a unique, sequentially incremented case identifier.
        Format: CASE-YYYYMMDD-XXXX (e.g. CASE-20261116-0001)

        Returns:
            str: Unique Case ID.
        """
        today_str = datetime.now().strftime("%Y%m%d")
        with self.db.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT case_id FROM cases WHERE case_id LIKE ? ORDER BY case_id DESC LIMIT 1", (f"CASE-{today_str}-%",))
            row = cur.fetchone()
            if row:
                match = re.search(r"CASE-\d{8}-(\d{4})", row["case_id"])
                if match:
                    next_idx = int(match.group(1)) + 1
                    return f"CASE-{today_str}-{next_idx:04d}"

            # Fallback to total count + 1 for the day
            cur.execute("SELECT COUNT(*) as cnt FROM cases WHERE case_id LIKE ?", (f"CASE-{today_str}-%",))
            cnt = cur.fetchone()["cnt"] + 1
            return f"CASE-{today_str}-{cnt:04d}"

    def generate_investigation_recommendations(
        self,
        transaction_amount: float,
        transaction_type: str,
        detected_patterns: List[str],
        risk_category: str,
        is_new_receiver: int = 0,
        receiver_age_days: int = 180,
        failed_attempts: int = 0,
        device_change: int = 0,
        location_mismatch: int = 0,
        suspicious_message: int = 0
    ) -> List[str]:
        """
        Synthesize concrete, defensive investigation recommendations based on actual indicators.

        Returns:
            List[str]: Tailored recommendations for human fraud investigators.
        """
        recs = [
            "Independently verify beneficiary identity via established out-of-band communication before authorizing clearance."
        ]

        if transaction_type.upper() == "COLLECT_REQUEST":
            recs.append(
                "Review inbound collect request channel: confirm sender understands entering a UPI PIN exclusively deducts funds, never credits them."
            )

        if is_new_receiver == 1 or receiver_age_days <= 14:
            recs.append(
                f"Examine newly registered beneficiary VPA ({receiver_age_days} days old) across enterprise blacklists for disposable mule patterns."
            )

        if transaction_amount > 3335.20:
            recs.append(
                f"Cross-reference high transfer amount (₹{transaction_amount:,.2f}) against sender's historical 30-day median ticket size."
            )

        if failed_attempts >= 2:
            recs.append(
                f"Inspect preceding session logs for {failed_attempts} authentication/passcode failure retries indicative of distress or coercion."
            )

        if device_change == 1 or location_mismatch == 1:
            recs.append(
                "Verify device fingerprint and network IP geolocation to evaluate potential SIM-swap or account takeover."
            )

        if suspicious_message == 1:
            recs.append(
                "Examine transaction remarks or accompanying message lures for social engineering tactics (e.g. fake KYC, billing threats, lottery)."
            )

        if not any("Pattern" in p or "Velocity" in p for p in detected_patterns) and len(recs) == 1:
            recs.append("Conduct routine customer profile review and verify that the payment purpose aligns with normal activity.")

        return recs

    def create_case(
        self,
        transaction_data: Dict[str, Any],
        priority: Optional[str] = None,
        investigator: str = "Unassigned",
        initial_notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new formal fraud investigation case from transaction telemetry.

        Args:
            transaction_data: Dict containing transaction and ML risk evaluation.
            priority: Optional priority ('Critical', 'High', 'Medium', 'Low').
            investigator: Assigned analyst name.
            initial_notes: Optional initial triage remarks.

        Returns:
            Dict[str, Any]: The newly created case record.

        Raises:
            ValueError: If transaction_id already has a registered case or inputs are invalid.
        """
        txid = str(
            transaction_data.get("transaction_id")
            or transaction_data.get("txn_id")
            or transaction_data.get("reference_id")
            or ""
        ).strip()

        if not txid:
            raise ValueError("Cannot create investigation case without a valid 'transaction_id'.")

        # Check existing
        existing = self.db.get_case_by_transaction_id(txid)
        if existing:
            raise ValueError(
                f"An investigation case already exists for transaction '{txid}' (Case ID: {existing['case_id']})."
            )

        # Extract values with safe defaults
        amount = float(transaction_data.get("transaction_amount", transaction_data.get("amount", 0.0)))
        if amount <= 0:
            raise ValueError(f"Transaction amount must be strictly positive (got: ₹{amount:.2f}).")

        if "receiver_name" in transaction_data and not str(transaction_data["receiver_name"]).strip():
            raise ValueError("Receiver name cannot be empty.")

        if "receiver_upi_id" in transaction_data:
            vpa = str(transaction_data["receiver_upi_id"]).strip()
            if not vpa:
                raise ValueError("Receiver UPI ID cannot be empty.")
            if "@" not in vpa:
                raise ValueError(f"Invalid UPI ID format: '{vpa}'. Must contain '@' provider suffix.")

        receiver_name = str(transaction_data.get("receiver_name", "Unknown Payee")).strip()
        receiver_upi_id = str(transaction_data.get("receiver_upi_id", "unknown@upi")).strip()
        tx_type = str(transaction_data.get("transaction_type", "P2P")).upper().strip()

        # Fraud model risk extraction
        prob_fraud = float(
            transaction_data.get("fraud_probability",
            transaction_data.get("prediction", {}).get("fraud_probability", 0.0))
        )
        risk_category = str(
            transaction_data.get("risk_category",
            transaction_data.get("risk_assessment", {}).get("risk_category", "LOW RISK"))
        ).upper()

        risk_score = float(
            transaction_data.get("risk_score",
            transaction_data.get("risk_assessment", {}).get("risk_score", prob_fraud * 100.0))
        )

        detected_patterns = list(transaction_data.get("detected_patterns", []))
        model_explanation = list(
            transaction_data.get("risk_explanations",
            transaction_data.get("model_explanation", []))
        )
        shap_attribution = dict(transaction_data.get("shap_attribution", {}))
        raw_telemetry = dict(transaction_data.get("raw_input", transaction_data.get("transaction_input", transaction_data)))
        nlp_analysis = transaction_data.get("nlp_analysis")

        # Determine default priority if not provided
        if not priority:
            if "HIGH" in risk_category or prob_fraud >= 0.70:
                assigned_priority = "Critical"
            elif "SUSPICIOUS" in risk_category or "MEDIUM" in risk_category or prob_fraud >= 0.30:
                assigned_priority = "High"
            else:
                assigned_priority = "Medium"
        else:
            p_cap = priority.capitalize()
            if p_cap not in VALID_PRIORITIES:
                raise ValueError(f"Invalid priority '{priority}'. Must be one of: {VALID_PRIORITIES}")
            assigned_priority = p_cap

        # Synthesize recommendations
        recommendations = self.generate_investigation_recommendations(
            transaction_amount=amount,
            transaction_type=tx_type,
            detected_patterns=detected_patterns,
            risk_category=risk_category,
            is_new_receiver=int(raw_telemetry.get("is_new_receiver", 0)),
            receiver_age_days=int(raw_telemetry.get("receiver_age_days", 180)),
            failed_attempts=int(raw_telemetry.get("failed_attempts", 0)),
            device_change=int(raw_telemetry.get("device_change", 0)),
            location_mismatch=int(raw_telemetry.get("location_mismatch", 0)),
            suspicious_message=int(raw_telemetry.get("suspicious_message", 0))
        )

        case_id = self.generate_next_case_id()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        case_record = {
            "case_id": case_id,
            "transaction_id": txid,
            "created_at": now_str,
            "updated_at": now_str,
            "status": "Open",
            "priority": assigned_priority,
            "assigned_investigator": investigator,
            "findings": "Case opened. Pending forensic triage and beneficiary verification.",
            "resolution_timestamp": None,
            "transaction_amount": amount,
            "receiver_name": receiver_name,
            "receiver_upi_id": receiver_upi_id,
            "transaction_type": tx_type,
            "fraud_probability": round(prob_fraud, 4),
            "risk_category": risk_category,
            "risk_score": round(risk_score, 1),
            "detected_patterns": detected_patterns,
            "model_explanation": model_explanation,
            "shap_attribution": shap_attribution,
            "raw_telemetry": raw_telemetry,
            "nlp_analysis": nlp_analysis,
            "recommendations": recommendations
        }

        # Persist to database
        self.db.insert_case(case_record)

        # Add initial note if provided
        if initial_notes:
            self.db.add_note(case_id, initial_notes, author=investigator)

        return self.get_case(case_id)

    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve case record by Case ID."""
        return self.db.get_case(case_id)

    def create_case_from_transaction(
        self,
        transaction_id: str,
        amount: float,
        transaction_type: str = "P2P",
        receiver_name: str = "Unknown Payee",
        receiver_upi_id: str = "unknown@upi",
        fraud_probability: float = 0.0,
        risk_category: str = "LOW RISK",
        risk_score: float = 0.0,
        raw_telemetry: Optional[Dict[str, Any]] = None,
        priority: Optional[str] = None
    ) -> str:
        """
        Convenience method to instantiate an investigation case from distinct transaction fields.

        Returns:
            str: Created case_id.
        """
        txn_data = {
            "transaction_id": transaction_id,
            "transaction_amount": amount,
            "transaction_type": transaction_type,
            "receiver_name": receiver_name,
            "receiver_upi_id": receiver_upi_id,
            "fraud_probability": fraud_probability,
            "risk_category": risk_category,
            "risk_score": risk_score,
            "raw_input": raw_telemetry or {}
        }
        res = self.create_case(txn_data, priority=priority)
        return res["case_id"]

    def list_cases(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        search_query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List cases with filtering and search."""
        return self.db.list_cases(status=status, priority=priority, search_query=search_query)

    def update_case_status(
        self,
        case_id: str,
        new_status: str,
        actor: str = "Analyst",
        notes: Optional[str] = None
    ) -> bool:
        """Update case status."""
        st = new_status.strip().title()
        if st not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{new_status}'. Must be one of: {VALID_STATUSES}")
        return self.db.update_status(case_id=case_id, new_status=st, actor=actor, notes=notes)

    def update_case_priority(
        self,
        case_id: str,
        new_priority: str,
        actor: str = "Analyst"
    ) -> bool:
        """Update case investigation priority."""
        pr = new_priority.strip().capitalize()
        if pr not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority '{new_priority}'. Must be one of: {VALID_PRIORITIES}")
        return self.db.update_priority(case_id=case_id, new_priority=pr, actor=actor)

    def update_case_findings(
        self,
        case_id: str,
        findings: str,
        actor: str = "Analyst"
    ) -> bool:
        """Record formal case findings."""
        f_text = str(findings).strip()
        if not f_text:
            raise ValueError("Findings text cannot be empty.")
        return self.db.update_findings(case_id=case_id, findings=f_text, actor=actor)

    def add_case_note(
        self,
        case_id: str,
        note_text: str,
        author: str = "Analyst"
    ) -> Dict[str, Any]:
        """Log an investigation note."""
        return self.db.add_note(case_id=case_id, note_text=note_text, author=author)

    def get_case_timeline(self, case_id: str) -> List[Dict[str, Any]]:
        """Retrieve chronological audit timeline."""
        return self.db.get_timeline(case_id)

    def get_case_notes(self, case_id: str) -> List[Dict[str, Any]]:
        """Retrieve investigator notes."""
        return self.db.get_notes(case_id)

    def get_case_counts(self) -> Dict[str, int]:
        """Retrieve operational dashboard counts."""
        return self.db.get_case_counts()

