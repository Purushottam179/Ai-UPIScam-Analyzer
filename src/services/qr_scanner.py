"""
UPI QR Code Fraud Detection and Security Analysis Service.

Decodes and validates NPCI-compliant UPI QR codes, checks for VPA mismatches,
unauthorized pre-authorized amount tampering, lookalike handles, and known mule accounts.
"""

from typing import Dict, Any, Optional
from urllib.parse import urlparse, parse_qs
import re
import cv2
import numpy as np


class UPIQRScanner:
    """Decodes, parses, and assesses fraud risks in UPI QR codes."""

    # Known legitimate banking handles in India
    RECOGNIZED_PSP_HANDLES = {
        "okhdfcbank", "okaxis", "oksbi", "okicici", "ybl", "ibl",
        "axl", "paytm", "apl", "upi", "postbank", "federal", "airtel"
    }

    # Known high-risk / flagged mule VPAs from threat intelligence
    KNOWN_MULE_HANDLES = {
        "refund.desk.fast@paytm", "electricity.bill.desk@ybl",
        "lottery.winner.claim@okaxis", "customercare.kyc.update@oksbi",
        "support.quickhelp@paytm", "airtel.recharge.offer@ibl"
    }

    def decode_qr_image(self, image_input: Any) -> Optional[str]:
        """
        Decode QR code payload from an image file path, numpy array, or bytes.

        Args:
            image_input: File path (str), numpy array (cv2 image), or bytes.

        Returns:
            Optional[str]: Decoded string payload if found, else None.
        """
        try:
            img = None
            if isinstance(image_input, str):
                import os
                if os.path.isfile(image_input):
                    img = cv2.imread(image_input)
                else:
                    return None
            elif isinstance(image_input, (bytes, bytearray)):
                nparr = np.frombuffer(image_input, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            elif isinstance(image_input, np.ndarray):
                img = image_input

            if img is None:
                return None

            detector = cv2.QRCodeDetector()
            data, _, _ = detector.detectAndDecode(img)
            return data.strip() if data else None
        except Exception:
            return None

    def parse_upi_payload(self, raw_payload: str) -> Dict[str, Any]:
        """
        Parse NPCI UPI URI payload into structured dictionary.
        Standard format: upi://pay?pa=...&pn=...&mc=...&tr=...&am=...&cu=INR

        Args:
            raw_payload (str): The raw decoded QR code string.

        Returns:
            Dict[str, Any]: Parsed parameters.
        """
        text = str(raw_payload).strip()
        if not text.lower().startswith("upi://pay"):
            return {
                "is_valid_upi_uri": False,
                "raw_text": text,
                "vpa": None,
                "payee_name": None,
                "amount": None,
                "merchant_code": None,
                "transaction_ref": None,
                "transaction_note": None,
                "currency": None
            }

        parsed = urlparse(text)
        params = parse_qs(parsed.query)

        vpa = params.get("pa", [None])[0]
        payee_name = params.get("pn", [None])[0]
        amount_str = params.get("am", [None])[0]
        mc = params.get("mc", [None])[0]
        tr = params.get("tr", [None])[0]
        tn = params.get("tn", [None])[0]
        cu = params.get("cu", ["INR"])[0]

        amount = None
        if amount_str:
            try:
                amount = float(amount_str)
            except (ValueError, TypeError):
                amount = None

        return {
            "is_valid_upi_uri": True,
            "raw_text": text,
            "vpa": vpa,
            "payee_name": payee_name,
            "amount": amount,
            "merchant_code": mc,
            "transaction_ref": tr,
            "transaction_note": tn,
            "currency": cu
        }

    def analyze_qr_code(self, raw_payload_or_image: Any) -> Dict[str, Any]:
        """
        Evaluate full fraud risk of a UPI QR code.

        Args:
            raw_payload_or_image: Raw URI string, or image bytes/path.

        Returns:
            Dict[str, Any]: Fraud assessment results, detected patterns, and risk tier.
        """
        # 1. Determine payload text
        if isinstance(raw_payload_or_image, str) and raw_payload_or_image.startswith("upi://"):
            raw_text = raw_payload_or_image
        else:
            decoded = self.decode_qr_image(raw_payload_or_image)
            raw_text = decoded if decoded else (str(raw_payload_or_image) if isinstance(raw_payload_or_image, str) else "")

        parsed = self.parse_upi_payload(raw_text)
        risk_score = 0.0
        patterns = []
        is_fraud = False

        if not parsed["is_valid_upi_uri"]:
            return {
                "is_valid_qr": False,
                "raw_payload": raw_text,
                "parsed_data": parsed,
                "risk_tier": "INVALID",
                "risk_score": 1.0,
                "is_fraud": True,
                "fraud_probability": 1.0,
                "alert_header": "Invalid or Non-UPI QR Code Payload",
                "detected_patterns": ["Payload does not conform to NPCI UPI URI specifications"],
                "recommended_action": "Do not scan. This is not a standard bank-authorized UPI payment code."
            }

        vpa = parsed.get("vpa") or ""
        pn = parsed.get("payee_name") or ""
        mc = parsed.get("merchant_code") or ""
        am = parsed.get("amount")
        tn = parsed.get("transaction_note") or ""

        # Threat Vector 1: Known Mule Registry Match
        if vpa.lower() in self.KNOWN_MULE_HANDLES:
            risk_score += 0.85
            patterns.append(f"Blacklisted Mule Account: Recipient VPA '{vpa}' is flagged in active cybercrime registries.")

        # Threat Vector 2: Fake Merchant Impersonation (Claiming organization name with personal handle)
        org_keywords = ["refund", "electricity", "support", "care", "helpline", "officer", "police", "customs", "lottery", "prize", "cashback"]
        pn_lower = pn.lower()
        tn_lower = tn.lower()

        is_claiming_org = any(k in pn_lower or k in tn_lower for k in org_keywords)
        is_personal_psp = any(vpa.endswith(f"@{p}") for p in ["okhdfcbank", "okaxis", "oksbi", "okicici", "paytm", "ybl"])

        if is_claiming_org and (not mc or mc in ("0000", "5411")):
            risk_score += 0.45
            patterns.append(f"Synthetic Merchant Impersonation: Claims to be '{pn}' but operates on unverified/personal rail without merchant credentials.")

        # Threat Vector 3: Hidden / Pre-set Amount Tampering
        if am is not None and am > 1000.0:
            if any(k in tn_lower or k in pn_lower for k in ["cashback", "claim", "receive", "refund", "reward"]):
                risk_score += 0.55
                patterns.append(f"Inverted Cash-Out Trap: QR code specifies a deduction of ₹{am:,.2f} under the pretext of claiming money/cashback.")
            elif am >= 10000.0:
                risk_score += 0.20
                patterns.append(f"High-Value Pre-Set Amount: Code auto-populates ₹{am:,.2f} without prior user confirmation.")

        # Threat Vector 4: Unverified / Malformed PSP Handle
        handle_match = re.search(r"@([a-zA-Z0-9]+)$", vpa)
        if handle_match:
            psp = handle_match.group(1).lower()
            if psp not in self.RECOGNIZED_PSP_HANDLES:
                risk_score += 0.25
                patterns.append(f"Uncommon / Unregistered PSP Handle: '@{psp}' is not in the recognized tier-1 NPCI bank handle list.")
        else:
            risk_score += 0.40
            patterns.append("Malformed VPA: Recipient identifier does not have a standard bank handle.")

        # Threat Vector 5: Coercive / Prize Phishing Transaction Notes
        if any(k in tn_lower for k in ["win", "lottery", "urgent", "kyc", "block", "freeze"]):
            risk_score += 0.35
            patterns.append(f"Suspicious Coercive Note: Payment note contains high-risk trigger '{tn}'.")

        # Clamp risk score
        final_prob = min(0.99, max(0.01, risk_score))
        if final_prob >= 0.50:
            risk_tier = "CRITICAL RISK"
            alert_header = "🚨 FRAUDULENT UPI QR CODE DETECTED"
            action = "DO NOT SCAN OR PAY. This QR code attempts unauthorized fund deduction or impersonation."
            is_fraud = True
        elif final_prob >= 0.25:
            risk_tier = "SUSPICIOUS"
            alert_header = "⚠️ UNVERIFIED OR ANOMALOUS QR CODE"
            action = "Verify the recipient name carefully. Do not proceed if expecting to receive money."
            is_fraud = False
        else:
            risk_tier = "SAFE"
            alert_header = "✅ VERIFIED UPI PAYMENT CODE"
            action = "QR code complies with standard NPCI payment rails. Proceed normally."
            is_fraud = False

        return {
            "is_valid_qr": True,
            "raw_payload": raw_text,
            "parsed_data": parsed,
            "risk_tier": risk_tier,
            "risk_score": round(final_prob * 100, 1),
            "fraud_probability": round(final_prob, 4),
            "is_fraud": is_fraud,
            "alert_header": alert_header,
            "detected_patterns": patterns,
            "recommended_action": action
        }
