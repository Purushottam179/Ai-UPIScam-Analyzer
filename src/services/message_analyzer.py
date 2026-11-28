"""
NLP Scam Message and Social Engineering Detection Service for UPI Payments.

Analyzes SMS alerts, payment request notes, QR code prompts, and transaction
remarks using a hybrid architecture:
1. Supervised Machine Learning (Trained TF-IDF + Multinomial Naive Bayes / Calibrated Classifier)
2. Domain-Specific Heuristic Pattern Matching (Urgency, PIN-theft, KYC, Lottery, Screen-sharing)
3. Domain Risk Rule Overrides (e.g. "Enter PIN to receive" automatically triggers HIGH RISK)

This is a non-blocking advisory detection tool designed to protect users
before they authenticate an irreversible UPI transaction.
"""

import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import re
import joblib
import numpy as np

BASE_DIR = Path(os.environ.get("UPI_BASE_DIR", Path(__file__).resolve().parent.parent.parent))
DEFAULT_MODEL_PATH = Path(
    os.environ.get(
        "UPI_MESSAGE_MODEL_PATH",
        BASE_DIR / "artifacts" / "models" / "message_model.joblib"
    )
)

# High-signal scam keywords and phrases across common Indian UPI threat vectors
DEFAULT_SCAM_KEYWORDS = [
    "electricity bill", "power disconnected", "power cut", "bill pending",
    "lottery", "lottery prize", "crore winner", "lakh winner", "lucky draw", "claim prize",
    "kyc expired", "kyc update", "pan card update", "aadhaar link", "account blocked",
    "account freeze", "account suspended", "verify identity",
    "cashback", "reward points", "scratch card", "claim cashback", "free gift",
    "enter upi pin", "enter pin to receive", "enter pin", "share otp", "send otp", "provide otp",
    "anydesk", "teamviewer", "quicksupport", "rustdesk", "screen share", "install support app",
    "customer care", "helpline", "toll free", "support executive", "refund department",
    "urgent payment", "immediate transfer", "penalty notice", "police warrant", "legal action",
    "scan qr code to receive", "qr code receive", "claim reward", "collect request",
    "click link", "update app", "apk download", "bank official", "rbi notice"
]

# Tactic categories and regex patterns for forensic classification
TACTIC_PATTERNS = {
    "UPI PIN / Credential Theft": [
        r"\b(?:enter|input|type|dial)\b.*?\b(?:upi\s*pin|pin|otp|mpin)\b.*?\b(?:receive|credit|claim|accept)\b",
        r"\b(?:enter|share|send|provide)\b.*?\b(?:otp|one\s*time\s*password|upi\s*pin|password)\b",
        r"\b(?:upi\s*pin|pin)\b.*?\bto\s*(?:receive|get|claim)\b"
    ],
    "Fake KYC & Account Suspension": [
        r"\b(?:kyc|pan|aadhaar)\b.*?\b(?:expired|pending|update|verify|block|suspended|inactive)\b",
        r"\b(?:account|sim|debit\s*card)\b.*?\b(?:blocked|freeze|suspended|deactivated|closed)\b"
    ],
    "Electricity Bill Disconnection Scam": [
        r"\b(?:electricity|power|bijli)\b.*?\b(?:bill|pending|overdue)\b",
        r"\b(?:power|electricity)\b.*?\b(?:disconnect|disconnection|cut\s*off|suspended)\b"
    ],
    "Lottery & Prize Lures": [
        r"\b(?:congratulations|winner|won|selected)\b.*?\b(?:lottery|crore|lakh|prize|jackpot|reward)\b",
        r"\b(?:claim|redeem)\b.*?\b(?:prize|reward|car|iphone|cash)\b"
    ],
    "Fake Cashback & Refunds": [
        r"\b(?:cashback|scratch\s*card|refund|reward)\b.*?\b(?:credited|pending|approved|claim)\b",
        r"\b(?:claim|receive)\b.*?\b(?:cashback|refund)\b"
    ],
    "Remote Access & Screen Sharing Trojan": [
        r"\b(?:anydesk|teamviewer|quicksupport|rustdesk|screen\s*share|airdroid)\b",
        r"\b(?:download|install)\b.*?\b(?:remote|support|verification)\s*(?:app|apk)\b"
    ],
    "Fake Customer Support Impersonation": [
        r"\b(?:customer\s*care|toll\s*free|helpdesk|support\s*executive|helpline)\b",
        r"\b(?:bank|rbi|npci)\b.*?\b(?:official|manager|officer)\b"
    ],
    "Urgent Coercion & Intimidation": [
        r"\b(?:urgent|immediately|within\s*\d+\s*(?:hours|mins|minutes)|final\s*notice)\b",
        r"\b(?:legal\s*action|police|fir|warrant|penalty|fine)\b"
    ],
    "Suspicious Payment Link / QR Trap": [
        r"<URL>",
        r"\b(?:scan\s*qr|qr\s*code)\b.*?\b(?:receive|accept|credit)\b",
        r"\b(?:click\s*link|open\s*url|download\s*apk)\b"
    ]
}


def clean_and_normalize_text(text: str) -> str:
    """
    Sanitize and normalize text while preserving high-signal phishing cues.

    Transformations:
    - Normalizes URLs to '<URL>' token.
    - Normalizes phone numbers to '<PHONE>' token.
    - Normalizes currency amounts to '<AMOUNT>' token.
    - Lowercases text and cleans whitespace.

    Args:
        text (str): Raw SMS message or payment request remark.

    Returns:
        str: Normalized, token-preserving text string.
    """
    if not isinstance(text, str):
        return ""

    t = text.strip()

    # 1. URL pattern normalization
    t = re.sub(r"https?://\S+|www\.\S+", "<URL>", t, flags=re.IGNORECASE)

    # 2. Phone number normalization (Indian 10-digit mobile or toll-free)
    t = re.sub(r"\b(?:(?:\+91|0)?\s*)?[6-9]\d{9}\b", "<PHONE>", t)
    t = re.sub(r"\b1800[-\s]?\d{3}[-\s]?\d{4}\b", "<PHONE>", t)

    # 3. Currency amount normalization (Rs. 500, Rs 15,000, ₹2,500)
    t = re.sub(r"(?:Rs\.?|INR|₹)\s*\d+[\d,]*", "<AMOUNT>", t, flags=re.IGNORECASE)

    # 4. Standard text lowercase
    t = t.lower()

    # 5. Remove excessive punctuation except semantic markers
    t = re.sub(r"[^\w\s<>]", " ", t)

    # 6. Collapse multiple whitespaces
    t = re.sub(r"\s+", " ", t).strip()

    return t


class MessageAnalyzer:
    """
    Service to detect fraudulent patterns and social engineering cues in payment text.

    Supports both standalone heuristic pattern matching and machine-learning
    inference with pre-trained TF-IDF vectorizers and calibrated classifiers.
    """

    def __init__(
        self,
        model_path: Optional[Union[str, Path]] = None,
        scam_keywords: Optional[List[str]] = None,
        auto_load: bool = True
    ):
        """
        Initialize the analyzer with a dictionary of known fraud triggers and optional ML model.

        Args:
            model_path (Optional[Union[str, Path]]): Path to saved joblib model bundle.
            scam_keywords (Optional[List[str]]): Custom list of scam phrases.
            auto_load (bool): Whether to auto-load the default model bundle if found.
        """
        self.scam_keywords = [kw.lower() for kw in (scam_keywords or DEFAULT_SCAM_KEYWORDS)]
        self.model = None
        self.vectorizer = None
        self.model_name = "Heuristic Rule-Based Engine (Fallback)"
        self.model_loaded = False

        target_path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        if auto_load and target_path.exists():
            self.load_model(target_path)

    def load_model(self, path: Union[str, Path]) -> bool:
        """
        Load the trained NLP model and TF-IDF vectorizer bundle.

        Args:
            path (Union[str, Path]): Path to message_model.joblib.

        Returns:
            bool: True if loaded successfully, False otherwise.
        """
        model_file = Path(path)
        if not model_file.exists():
            return False

        try:
            bundle = joblib.load(model_file)
            if isinstance(bundle, dict):
                self.model = bundle.get("model")
                self.vectorizer = bundle.get("vectorizer")
                self.model_name = bundle.get("model_name", "Trained NLP Classifier")
            else:
                self.model = bundle
                self.vectorizer = None
                self.model_name = type(self.model).__name__

            self.model_loaded = (self.model is not None and self.vectorizer is not None)
            return self.model_loaded
        except Exception:
            self.model_loaded = False
            return False

    def check_heuristics(self, text: str) -> Dict[str, Any]:
        """
        Scan text for known scam vectors and return heuristic flags and matches.
        Maintains backward compatibility with earlier project steps and test suites.

        Args:
            text (str): Input message or transaction remark.

        Returns:
            Dict[str, Any]: Identified keywords, match count, and heuristic score.
        """
        if not text or not isinstance(text, str):
            return {"matched_keywords": [], "heuristic_score": 0.0}

        cleaned = text.lower()
        matched = [kw for kw in self.scam_keywords if kw in cleaned]
        score = min(1.0, len(matched) * 0.35)

        return {
            "matched_keywords": matched,
            "heuristic_score": round(score, 2)
        }

    def classify_tactics(self, text: str) -> List[str]:
        """
        Identify social engineering tactics present in the text using regex rules.

        Args:
            text (str): Raw or cleaned text.

        Returns:
            List[str]: List of identified tactic names.
        """
        if not text:
            return []

        lower_text = text.lower()
        tactics = []

        for tactic_name, patterns in TACTIC_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, lower_text, re.IGNORECASE):
                    tactics.append(tactic_name)
                    break

        return tactics

    def analyze_message(
        self,
        text: str,
        model=None,
        vectorizer=None
    ) -> Dict[str, Any]:
        """
        Analyze payment text using heuristic regex matching and ML text classification.

        Args:
            text (str): Input payment note, transaction remark, or SMS message.
            model (optional): Fitted text classifier (overrides instance model if provided).
            vectorizer (optional): Fitted TF-IDF vectorizer (overrides instance vectorizer).

        Returns:
            Dict[str, Any]: Comprehensive NLP analysis result with backward-compatible fields.
        """
        if not isinstance(text, str):
            text = ""

        cleaned_text = clean_and_normalize_text(text)
        heuristics = self.check_heuristics(text)
        matched_keywords = heuristics["matched_keywords"]
        heuristic_score = heuristics["heuristic_score"]

        # Determine active ML estimator and vectorizer
        active_model = model if model is not None else self.model
        active_vectorizer = vectorizer if vectorizer is not None else self.vectorizer

        ml_score = 0.0
        if active_model is not None and active_vectorizer is not None and cleaned_text:
            try:
                features = active_vectorizer.transform([cleaned_text])
                if hasattr(active_model, "predict_proba"):
                    ml_score = float(active_model.predict_proba(features)[0][1])
                elif hasattr(active_model, "decision_function"):
                    df_val = float(active_model.decision_function(features)[0])
                    # Sigmoid transform for decision function
                    ml_score = float(1.0 / (1.0 + np.exp(-df_val)))
                else:
                    pred = int(active_model.predict(features)[0])
                    ml_score = 1.0 if pred == 1 else 0.0
            except Exception:
                ml_score = 0.0

        # Detect specific social engineering tactics
        detected_tactics = self.classify_tactics(text)

        # Critical domain override:
        # 1. Entering PIN to receive money is an absolute scam in UPI protocol
        # 2. Demanding remote desktop tools (AnyDesk, TeamViewer) for KYC or verification
        critical_pin_theft = any(
            tactic == "UPI PIN / Credential Theft" for tactic in detected_tactics
        ) or any("enter" in kw and "pin" in kw for kw in matched_keywords)

        critical_remote_tool = any(
            tactic == "Remote Access & Screen Sharing Trojan" for tactic in detected_tactics
        ) or any(tool in text.lower() for tool in ["anydesk", "teamviewer", "quicksupport", "rustdesk"])

        domain_override = critical_pin_theft or critical_remote_tool

        # Combine ML score and heuristic score
        if domain_override:
            final_risk_score = max(0.95, ml_score, heuristic_score)
        else:
            final_risk_score = max(heuristic_score, ml_score)

        final_risk_score = min(1.0, max(0.0, final_risk_score))

        # Assign Risk Tier
        if final_risk_score >= 0.70:
            risk_tier = "HIGH RISK"
            risk_level = "HIGH_RISK"
        elif final_risk_score >= 0.30:
            risk_tier = "SUSPICIOUS"
            risk_level = "SUSPICIOUS"
        else:
            risk_tier = "SAFE"
            risk_level = "SAFE"

        # Determine primary predicted category
        if detected_tactics:
            primary_category = detected_tactics[0]
        elif matched_keywords:
            primary_category = f"Suspicious Keywords ({matched_keywords[0]})"
        elif ml_score >= 0.50:
            primary_category = "General Phishing / Scam Lure"
        else:
            primary_category = "Legitimate Transaction Message"

        # Formulate Explainable Reasons
        reasons = []
        if critical_pin_theft:
            reasons.append("CRITICAL: Message asks user to enter UPI PIN or share OTP to receive money.")
        if critical_remote_tool:
            reasons.append("CRITICAL: Message instructs downloading remote screen-sharing software (AnyDesk/TeamViewer).")
        if "Fake KYC & Account Suspension" in detected_tactics:
            reasons.append("Urgent threat of bank account freeze or KYC suspension detected.")
        if "Electricity Bill Disconnection Scam" in detected_tactics:
            reasons.append("Fake electricity bill disconnection threat detected.")
        if "Lottery & Prize Lures" in detected_tactics:
            reasons.append("Unsolicited lottery or prize winnings notification detected.")
        if "Fake Cashback & Refunds" in detected_tactics:
            reasons.append("Deceptive cashback or refund claim incentive detected.")
        if "<URL>" in cleaned_text or "Suspicious Payment Link / QR Trap" in detected_tactics:
            reasons.append("Suspicious hyperlink or external payment page detected.")
        if not reasons and matched_keywords:
            reasons.append(f"Identified high-risk fraud keywords: {', '.join(matched_keywords[:4])}.")
        if not reasons and ml_score >= 0.30:
            reasons.append(f"NLP statistical model flagged semantic similarity to known cyber scams ({ml_score*100:.1f}% confidence).")
        if not reasons:
            reasons.append("No social engineering tactics or known scam keywords detected.")

        # Formulate Actionable Recommendations
        recommendations = []
        if critical_pin_theft:
            recommendations.append("GOLDEN RULE OF UPI: You NEVER need to enter your UPI PIN to RECEIVE money. UPI PIN is only entered to PAY.")
            recommendations.append("Never share OTP or your UPI PIN with anyone over call, SMS, or WhatsApp.")
        if critical_remote_tool:
            recommendations.append("NEVER install AnyDesk, TeamViewer, QuickSupport, or any screen-sharing app on instruction from an unknown caller.")
        if "Fake KYC & Account Suspension" in detected_tactics:
            recommendations.append("Banks never threaten account suspension via SMS links. Visit your nearest official bank branch or use the official mobile app.")
        if "Electricity Bill Disconnection Scam" in detected_tactics:
            recommendations.append("Verify electricity bill status only on the state power corporation's official portal. Do not call numbers in the SMS.")
        if "<URL>" in cleaned_text:
            recommendations.append("Do not click links or download APK files from unknown senders.")
        if not recommendations:
            if risk_tier == "SAFE":
                recommendations.append("Transaction message appears standard. Always verify receiver details before authorizing payment.")
            else:
                recommendations.append("Exercise caution. Verify receiver identity and purpose before entering your UPI PIN.")

        return {
            # Backward-compatible keys:
            "text": text,
            "matched_keywords": matched_keywords,
            "heuristic_score": round(heuristic_score, 2),
            "ml_text_score": round(ml_score, 4),
            "final_text_risk_score": round(final_risk_score, 4),
            # Rich Step 12 analysis keys:
            "cleaned_text": cleaned_text,
            "scam_probability": round(final_risk_score, 4),
            "risk_level": risk_level,
            "risk_tier": risk_tier,
            "is_scam": final_risk_score >= 0.30,
            "predicted_category": primary_category,
            "detected_tactics": detected_tactics,
            "domain_override_triggered": domain_override,
            "reasons": reasons,
            "recommendations": recommendations,
            "engine_used": self.model_name if self.model_loaded else "Heuristic Engine",
            "disclaimer": "This is an AI advisory screening tool. It does not replace personal diligence or bank-level authentication."
        }

    def analyze(self, text: str) -> Dict[str, Any]:
        """Convenience alias for analyze_message."""
        return self.analyze_message(text)


if __name__ == "__main__":
    analyzer = MessageAnalyzer()
    samples = [
        "Dear Customer, your electricity power will be disconnected tonight at 9:30 PM due to unpaid bill. Call 9876543210 immediately.",
        "Congratulations! You have won Rs 25,00,000 in KBC Lucky Draw. Claim your lottery now at http://kbc-winner.xyz",
        "Your SBI account has been blocked due to pending KYC. Click http://sbi-kyc.com/update to verify Aadhaar and PAN immediately.",
        "To receive your cashback of Rs 500, please open the link and enter your UPI PIN.",
        "Your account XX1234 was debited by Rs. 250.00 on 16-11-2026. Ref UPI/123456789. If not done by you, contact bank.",
        "Payment of Rs. 150 for Grocery at Sharma Store."
    ]

    print("=" * 70)
    print(" SAMPLE NLP SCAM MESSAGE ANALYZER DEMONSTRATION")
    print("=" * 70)
    for sample in samples:
        res = analyzer.analyze_message(sample)
        print(f"\nMessage: '{sample[:65]}...'")
        print(f"Risk Tier: {res['risk_tier']} | Scam Prob: {res['scam_probability']*100:.1f}% | Category: {res['predicted_category']}")
        print(f"Reasons: {res['reasons'][0]}")
        print(f"Recommendation: {res['recommendations'][0]}")
    print("=" * 70)
