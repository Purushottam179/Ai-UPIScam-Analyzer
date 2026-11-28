"""
Automated National Cyber Crime Reporting Portal (1930 / FIR) Evidence Dossier Generator.

Formats standardized cyber incident complaints compliant with Indian law enforcement standards,
referencing Section 66D IT Act, Section 318(4) BNS, and RBI Zero-Liability Guidelines.
"""

from typing import Dict, Any, Optional
from datetime import datetime


class CybercrimeDossierGenerator:
    """Generates formal evidentiary dossiers for reporting financial cyber fraud to 1930 & cybercrime.gov.in."""

    @classmethod
    def generate_dossier(
        cls,
        case_or_transaction: Dict[str, Any],
        complainant_name: str = "Victim Account Holder",
        complainant_phone: str = "+91-XXXXXXXXXX",
        police_station: str = "Cyber Crime Police Station",
        bank_name: str = "Bank of India / PSP Rail"
    ) -> Dict[str, Any]:
        """
        Generate formal legal complaint text and structured evidence pack.

        Args:
            case_or_transaction: Case or transaction dictionary.
            complainant_name: Name of victim.
            complainant_phone: Phone number of victim.
            police_station: Jurisdiction cyber cell.
            bank_name: Bank where victim holds account.

        Returns:
            Dict[str, Any]: Formatted markdown complaint, copyable text, and statutory citations.
        """
        tx_id = (
            case_or_transaction.get("transaction_id")
            or case_or_transaction.get("reference_id")
            or case_or_transaction.get("case_id", "UPI-INCIDENT-UNKNOWN")
        )
        amt = case_or_transaction.get("transaction_amount") or case_or_transaction.get("amount", 0.0)
        if isinstance(amt, str):
            amt = float(amt.replace("₹", "").replace(",", "").strip() or 0.0)

        payee_vpa = (
            case_or_transaction.get("receiver_upi_id")
            or case_or_transaction.get("receiver_vpa")
            or "Unknown Suspect VPA"
        )
        payee_name = case_or_transaction.get("receiver_name", "Unverified Beneficiary")
        timestamp = case_or_transaction.get("created_at") or case_or_transaction.get("timestamp") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        risk_cat = case_or_transaction.get("risk_category", "HIGH RISK / CONFIRMED FRAUD")
        risk_score = case_or_transaction.get("risk_score") or case_or_transaction.get("fraud_probability", 0.90)
        patterns = case_or_transaction.get("detected_patterns", ["Inbound Coercive Payment Solicitation", "New Mule Beneficiary"])

        complaint_text = f"""
FORMAL COMPLAINT OF ONLINE FINANCIAL FRAUD / CYBER CRIME
TO: The Officer-in-Charge, {police_station}
COPIED TO: National Cyber Crime Reporting Portal (cybercrime.gov.in) & 1930 Helpline Desk
DATE OF FILING: {datetime.now().strftime("%d-%B-%Y %H:%M:%S")}

1. COMPLAINANT PARTICULARS:
   - Full Name: {complainant_name}
   - Contact Mobile: {complainant_phone}
   - Victim Financial Rail: {bank_name}

2. INCIDENT & TRANSACTION PARTICULARS:
   - Disputed Transaction / Reference ID: {tx_id}
   - Date & Time of Incident: {timestamp}
   - Disputed Amount Siphoned / Initiated: INR {amt:,.2f}
   - Beneficiary Account / Suspect VPA: {payee_vpa}
   - Name Displayed on Screen: {payee_name}

3. FORENSIC EVIDENCE & ATTRIBUTION SUMMARY:
   - Automated Threat Assessment: {risk_cat} (Risk Confidence Score: {risk_score})
   - Identified Modus Operandi & Threat Vectors:
{chr(10).join(f"     * {p}" for p in patterns)}

4. RELEVANT STATUTORY PROVISIONS & LEGAL CITATIONS:
   - Section 66D of Information Technology Act, 2000 (Cheating by personation using computer resource / mobile device).
   - Section 43A of Information Technology Act, 2000 (Failure to protect sensitive data / compensation for financial harm).
   - Section 318(4) of Bharatiya Nyaya Sanhita, 2023 (formerly Section 420 IPC) (Cheating and dishonestly inducing transfer of funds).
   - Reserve Bank of India Master Circular (RBI/2017-18/15): Customer protection & zero liability for reported electronic banking fraud.

5. URGENT RELIEF REQUESTED:
   - Immediate freeze / lien marking on suspect VPA '{payee_vpa}' and associated destination bank account.
   - Issuance of formal acknowledgment for submission to issuing bank within 72 hours under RBI Zero-Liability mandate.
   - Initiation of criminal investigation to trace the digital footprint, IMEI, and KYC of the beneficiary.

PRAYER:
I hereby certify that the information furnished above is true to the best of my knowledge and belief. I request you to urgently register an FIR and instruct the nodal cybercrime team to block the fraudulent funds before ATM withdrawal.

Respectfully Submitted,
{complainant_name}
Contact: {complainant_phone}
"""

        return {
            "incident_id": tx_id,
            "disputed_amount": amt,
            "suspect_vpa": payee_vpa,
            "complaint_markdown": complaint_text.strip(),
            "statutory_sections": [
                "Section 66D, Information Technology Act, 2000",
                "Section 43A, Information Technology Act, 2000",
                "Section 318(4), Bharatiya Nyaya Sanhita (BNS) 2023 / Section 420 IPC",
                "RBI Customer Protection Master Circular (RBI/2017-18/15)"
            ],
            "action_checklist": [
                "1. Immediately call 1930 to trigger a banking lien on the suspect account.",
                "2. Submit this dossier text on https://cybercrime.gov.in.",
                "3. Submit the acknowledgment copy to your bank within 72 hours for zero-liability coverage."
            ]
        }
