"""
Scam Scenario Simulator Service.
Provides curated, domain-accurate UPI fraud scenarios, cross-scenario benchmarking,
educational threat intelligence, and interactive quiz challenge evaluations.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime

from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer

# 10 Curated Fictional UPI Scam Scenarios
SCENARIOS_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "scenario_01",
        "name": "Fake Customer Care Scam",
        "category": "Customer Support Impersonation",
        "description": "User encounters a fraudulent helpline number online. The fake executive claims to process a refund for a failed grocery delivery and requests the user to approve a payment link.",
        "receiver_name": "QuickCare Refund Helpdesk",
        "receiver_upi_id": "refund.supporthelp@okhdfcbank",
        "transaction_amount": 4999.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 17,
        "sender_transaction_count": 2,
        "receiver_age_days": 8,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Your failed refund of Rs 4999 is approved. Enter your UPI PIN on this collect request to receive funds into your bank account.",
        "how_it_works": "Scammers publish fake customer care numbers on Google search and social media. When victims call about a refund or complaint, scammers initiate an inbound Collect Request and claim entering a PIN is necessary to receive the money.",
        "why_people_fall_for_it": "Users believe they initiated contact with an official company helpline, lowering their skepticism.",
        "warning_signs": "Inbound Collect Request received; caller insists PIN is required to 'receive' money; contact number was obtained from an unverified web search.",
        "how_to_stay_protected": "Never look up customer care numbers on generic search engines. Always obtain support details directly from inside the official application."
    },
    {
        "id": "scenario_02",
        "name": "Fake KYC Update Scam",
        "category": "KYC & Identity Phishing",
        "description": "User receives an alarming SMS threatening immediate deactivation of their bank account or mobile SIM unless an urgent KYC verification fee is authorized.",
        "receiver_name": "SBI KYC Verification Cell",
        "receiver_upi_id": "sbikyc.updatecell@ybl",
        "transaction_amount": 1500.0,
        "transaction_type": "P2P",
        "transaction_hour": 14,
        "sender_transaction_count": 4,
        "receiver_age_days": 5,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Dear customer your SBI bank account is blocked due to incomplete KYC! Update PAN and Aadhaar immediately at http://sbi-kyc-verify.net",
        "how_it_works": "Fraudsters send bulk SMS messages claiming account suspension. Victims panic and either click a phishing link or send a 'verification fee' to an attacker-controlled mule VPA.",
        "why_people_fall_for_it": "Fear of losing access to banking services and strict deadlines (e.g. 'within 24 hours') create cognitive tunnel vision.",
        "warning_signs": "SMS sent from personal 10-digit mobile numbers; urgent threats of freeze or penalty; unofficial web URLs.",
        "how_to_stay_protected": "Banks never threaten account suspension via SMS links or demand payment to update KYC. Visit your bank branch or use the official banking app."
    },
    {
        "id": "scenario_03",
        "name": "Electricity Bill Payment Scam",
        "category": "Utility Disconnection Extortion",
        "description": "Urgent notification alleging overdue power bills, threatening immediate power cut at 9:30 PM unless a bill transfer is made to an officer's UPI ID.",
        "receiver_name": "State Electricity Billing Cell",
        "receiver_upi_id": "urgent.power.bill@okaxis",
        "transaction_amount": 14500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 20,
        "sender_transaction_count": 1,
        "receiver_age_days": 7,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Dear consumer your electricity power will be disconnected at 9:30 PM due to pending bill Rs 14,500. Call electricity officer at 9876543210 immediately.",
        "how_it_works": "Scammers send notices in late evening when government offices are closed, coercing victims into settling fake dues via personal UPI addresses.",
        "why_people_fall_for_it": "The prospect of an immediate blackout in the evening causes distress and prompts hasty payments.",
        "warning_signs": "Threat of power cut on the same evening; notice sent via WhatsApp or standard SMS; instructs calling a private mobile number.",
        "how_to_stay_protected": "Check bill status solely on the official state electricity portal or consumer portal. Power corporations never accept payments to personal VPAs."
    },
    {
        "id": "scenario_04",
        "name": "Cashback and Reward Scam",
        "category": "Promotional Lures",
        "description": "Victim receives a message claiming they unlocked a scratch card or loyalty cashback reward, directing them to approve a collect request to claim the amount.",
        "receiver_name": "GooglePay Cashback Desk",
        "receiver_upi_id": "cashback.reward750@axl",
        "transaction_amount": 750.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 16,
        "sender_transaction_count": 3,
        "receiver_age_days": 12,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Congratulations! You have received a cashback reward of Rs 750. Please click to approve the collect request and enter your 6-digit UPI PIN to receive money in your bank account.",
        "how_it_works": "The attacker disguises a collect request as a 'cashback credit'. The victim enters their MPIN assuming it confirms incoming money, but the action debits funds.",
        "why_people_fall_for_it": "Greed and excitement over 'free' cashback rewards overpower standard caution.",
        "warning_signs": "Request instructs user to enter PIN to 'receive' money; unsolicited cashback for unknown transactions.",
        "how_to_stay_protected": "Remember the Golden Rule of UPI: Entering your UPI PIN always deducts money from your account. You NEVER need a PIN to receive cashbacks."
    },
    {
        "id": "scenario_05",
        "name": "Lottery and Prize Scam",
        "category": "Prize & Sweepstakes Fraud",
        "description": "Victim is notified they won a ₹25,00,000 jackpot in a nationwide lucky draw (e.g. KBC) but must pay a refundable tax or registration fee to claim it.",
        "receiver_name": "KBC Prize Distribution Office",
        "receiver_upi_id": "kbc.lottery.cell25@icici",
        "transaction_amount": 25000.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 15,
        "sender_transaction_count": 2,
        "receiver_age_days": 4,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Congratulations! Your mobile number has won Rs 25,00,000 in KBC Lucky Draw 2026. Claim your prize money at http://kbc-reward-claim.xyz",
        "how_it_works": "Fraudsters claim the victim won an enormous prize in a contest they never entered, demanding an upfront 'processing charge' or 'GST deposit'.",
        "why_people_fall_for_it": "The prospect of life-changing wealth creates an emotional high that suspends rational verification.",
        "warning_signs": "Winning a contest you never entered; demand for upfront fee to release prize; communication via WhatsApp voice notes with celebrity photos.",
        "how_to_stay_protected": "Legitimate lotteries and sweepstakes never require winners to pay fees via UPI. Ignore all unsolicited lottery announcements."
    },
    {
        "id": "scenario_06",
        "name": "QR Code Payment Scam",
        "category": "Marketplace QR Trap",
        "description": "A fraudulent buyer on an online marketplace (OLX, Quikr) agrees to buy second-hand furniture and sends a QR code claiming 'Scan this to receive your advance payment'.",
        "receiver_name": "Marketplace Buyer Desk",
        "receiver_upi_id": "olx.buyer.advance@paytm",
        "transaction_amount": 8000.0,
        "transaction_type": "P2M",
        "transaction_hour": 13,
        "sender_transaction_count": 5,
        "receiver_age_days": 15,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Scan this QR code to receive advance payment of Rs 8000 for your old sofa set directly into your bank.",
        "how_it_works": "The scammer sends a 'Pay' QR code instead of sending funds. When the seller scans the code and enters their MPIN, money is deducted from their account.",
        "why_people_fall_for_it": "Sellers eager to finalize a sale without haggling trust the buyer's claims about modern UPI mechanics.",
        "warning_signs": "Buyer insists on paying via QR code instead of simple VPA transfer; buyer refuses in-person inspection.",
        "how_to_stay_protected": "Scanning a QR code and entering your PIN is strictly for SENDING money. To receive money, you only need to share your mobile number or VPA."
    },
    {
        "id": "scenario_07",
        "name": "Fake Police or Government Authority Scam",
        "category": "Digital Arrest & Coercion",
        "description": "Scammers impersonating Police or Customs officers claim a courier parcel containing narcotics was intercepted in the victim's name, demanding immediate 'bail fee' transfer.",
        "receiver_name": "Cyber Crime Clearance Cell",
        "receiver_upi_id": "police.clearance.case@sbi",
        "transaction_amount": 85000.0,
        "transaction_type": "P2P",
        "transaction_hour": 23,
        "sender_transaction_count": 8,
        "receiver_age_days": 3,
        "is_new_receiver": 1,
        "location_mismatch": 1,
        "failed_attempts": 2,
        "device_change": 0,
        "message_text": "URGENT: Arrest warrant issued by Cyber Police regarding parcel seizure. Transfer clearance penalty of Rs 85,000 within 2 hours to avoid arrest.",
        "how_it_works": "Attackers place video calls wearing fake police uniforms with simulated police station backdrops, intimidating victims into emergency transfers under 'digital arrest'.",
        "why_people_fall_for_it": "Intense terror of criminal prosecution, public humiliation, and law enforcement authority.",
        "warning_signs": "Threats of immediate arrest over video calls; demands for fund transfers to 'verify' bank accounts; secrecy demands.",
        "how_to_stay_protected": "No police or government agency in India arrests people over video calls or demands money via UPI. Disconnect and report immediately to 1930."
    },
    {
        "id": "scenario_08",
        "name": "Remote Access Application Scam",
        "category": "Screen-Sharing Trojan",
        "description": "Scammer poses as a technical support agent resolving an app glitch and convinces the user to install AnyDesk or TeamViewer to 'fix' their payment setup.",
        "receiver_name": "Tech Support Helpdesk",
        "receiver_upi_id": "techsupport.anydesk@axl",
        "transaction_amount": 45000.0,
        "transaction_type": "P2P",
        "transaction_hour": 3,
        "sender_transaction_count": 14,
        "receiver_age_days": 9,
        "is_new_receiver": 1,
        "location_mismatch": 1,
        "failed_attempts": 3,
        "device_change": 1,
        "message_text": "Please install AnyDesk application from play store and share 9-digit code with support agent for remote verification of your failed refund.",
        "how_it_works": "Once the victim installs a remote desktop tool, the scammer views their mobile screen in real time, capturing OTPs, observing PIN entry, and draining the account.",
        "why_people_fall_for_it": "Victims believe they are receiving hands-on technical guidance for a complex technical glitch.",
        "warning_signs": "Caller asks to download AnyDesk, TeamViewer, QuickSupport, or RustDesk; caller asks to share numerical screen-cast codes.",
        "how_to_stay_protected": "NEVER install remote desktop applications on instruction from anyone claiming to be from customer support or a bank."
    },
    {
        "id": "scenario_09",
        "name": "UPI Collect Request Scam",
        "category": "Deceptive Payment Pull",
        "description": "Victim receives an unsolicited UPI Collect Request notification disguised with payment remarks such as 'Refund Approved - Tap to Pay'.",
        "receiver_name": "Payment Gateway Settlement",
        "receiver_upi_id": "payment.gateway.refund@ybl",
        "transaction_amount": 3500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 18,
        "sender_transaction_count": 2,
        "receiver_age_days": 18,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Refund of Rs 3500 approved for your cancelled order. Tap to enter PIN and collect funds.",
        "how_it_works": "The UPI protocol allows any VPA to send a payment request to another VPA. Scammers add misleading remarks like 'Payment Successful' or 'Refund Credit' to trick the recipient.",
        "why_people_fall_for_it": "Rushed users see 'Refund' in the transaction note and tap 'Pay' without noticing it is a debit request.",
        "warning_signs": "Unprompted collect request notification appearing on your UPI app; wording implies receiving money while the button says 'Pay'.",
        "how_to_stay_protected": "Always decline unsolicited collect requests. Legitimate refunds credit your bank account automatically without requiring manual authorization."
    },
    {
        "id": "scenario_10",
        "name": "Suspicious Payment Link Scam",
        "category": "Malicious Link / APK Lure",
        "description": "User receives a WhatsApp broadcast offering an unbelievable 1-year unlimited mobile recharge for ₹499 via a shortened payment link.",
        "receiver_name": "Mega Discount Deals",
        "receiver_upi_id": "instant.discount.store@okhdfcbank",
        "transaction_amount": 499.0,
        "transaction_type": "P2M",
        "transaction_hour": 12,
        "sender_transaction_count": 6,
        "receiver_age_days": 20,
        "is_new_receiver": 1,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "message_text": "Recharge 1 year unlimited 5G plan for Rs 499 only! Download APK and pay at http://jio-5g-discount.top",
        "how_it_works": "The shortened URL directs the victim to a fake phishing payment gateway or prompts them to install an Android APK that intercepts SMS messages and OTPs.",
        "why_people_fall_for_it": "Extremely steep discounts on recurring expenses (telecom recharge, OTT subscriptions) create high temptation.",
        "warning_signs": "Offers that appear too good to be true; shortened URLs (bit.ly) or non-official domains (.top, .xyz); prompts to install APK files.",
        "how_to_stay_protected": "Purchase mobile recharges only through official telecom operator apps or verified PSP gateways."
    }
]

# 10 Curated Quiz Challenge Questions
QUIZ_QUESTIONS: List[Dict[str, Any]] = [
    {
        "id": 1,
        "situation": "You listed your used bicycle on an online marketplace. A buyer sends you a QR code on WhatsApp saying: 'Scan this QR code and type your UPI PIN to receive the advance ₹2,500.'",
        "payee_name": "Online Buyer",
        "amount": "₹2,500.00",
        "channel": "P2M (QR Scan)",
        "message": "Scan this QR code to receive your advance payment of Rs 2500.",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Highly Suspicious",
        "explanation": "Scanning a QR code and entering your UPI PIN is STRICTLY for deducting/sending money from your bank account. You NEVER need to enter your PIN to receive money.",
        "warning_indicators": ["Buyer demands QR scan to pay", "Asks user to enter UPI PIN to receive funds"],
        "recommendation": "Immediately decline. Never scan QR codes or type your UPI PIN when receiving funds."
    },
    {
        "id": 2,
        "situation": "You are at a local supermarket checking out groceries. You scan the merchant's physical BharatQR standee on the counter for ₹840.",
        "payee_name": "Fresh Supermarket Ltd",
        "amount": "₹840.00",
        "channel": "P2M",
        "message": "Supermarket grocery purchase",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Safe",
        "explanation": "In-person physical merchant QR payments during regular business hours for standard shopping values fit normal, routine transaction behavior.",
        "warning_indicators": ["None (Routine daytime merchant payment)"],
        "recommendation": "Verify the merchant name on your UPI screen matches the store name before confirming."
    },
    {
        "id": 3,
        "situation": "You receive an SMS from a standard 10-digit mobile number: 'Dear consumer your electricity power will be disconnected at 9:30 PM due to unpaid bill. Call helpline officer immediately.'",
        "payee_name": "Electricity Helpline Officer",
        "amount": "₹14,500.00",
        "channel": "COLLECT_REQUEST",
        "message": "Your electricity power will be disconnected at 9:30 PM due to unpaid bill. Call 9876543210 immediately.",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Highly Suspicious",
        "explanation": "Electricity departments never send disconnection threats from personal mobile numbers or instruct bill payments via personal UPI Collect Requests.",
        "warning_indicators": ["Same-day power cut threat", "Personal mobile sender", "Demands payment to individual VPA"],
        "recommendation": "Ignore the SMS. Check your official electricity bill status only on your state power board portal."
    },
    {
        "id": 4,
        "situation": "Your college friend transfers ₹400 for movie tickets, and you send ₹200 back for parking via your contacts list.",
        "payee_name": "College Friend",
        "amount": "₹200.00",
        "channel": "P2P",
        "message": "Parking share",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Safe",
        "explanation": "Peer-to-peer transfers between established contacts with prior verified transaction history represent low-risk, routine UPI usage.",
        "warning_indicators": ["None (Established beneficiary contact)"],
        "recommendation": "Standard transfer. Ensure payment is sent to your friend's verified UPI ID."
    },
    {
        "id": 5,
        "situation": "You receive a pop-up collect request on your UPI app from an unknown address with the note: 'Refund Approved: Enter MPIN to claim ₹1,200 cashback.'",
        "payee_name": "Cashback Refund Desk",
        "amount": "₹1,200.00",
        "channel": "COLLECT_REQUEST",
        "message": "Refund Approved: Enter MPIN to claim Rs 1200 cashback.",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Highly Suspicious",
        "explanation": "Collect Requests always debit funds. Attackers craft deceptive notes containing words like 'Refund' or 'Cashback' to trick users into typing their MPIN.",
        "warning_indicators": ["Unsolicited collect request", "Deceptive refund note", "Requires PIN entry"],
        "recommendation": "Decline the collect request immediately and block the sender's VPA in your UPI app."
    },
    {
        "id": 6,
        "situation": "A caller claiming to be from your bank's tech support instructs you to install 'AnyDesk' to fix a failed transaction refund.",
        "payee_name": "Bank Support Agent",
        "amount": "₹25,000.00",
        "channel": "P2P",
        "message": "Install AnyDesk app from play store for remote verification of your failed refund.",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Highly Suspicious",
        "explanation": "AnyDesk, TeamViewer, and QuickSupport are remote screen-sharing tools. Installing them allows scammers to capture your OTPs and view your PIN entry in real time.",
        "warning_indicators": ["Demand to install remote screen-sharing software", "Caller asks for screen-cast access code"],
        "recommendation": "Hang up immediately. Never install screen-sharing applications on instruction from any caller."
    },
    {
        "id": 7,
        "situation": "You receive a WhatsApp message congratulating you on winning ₹25,00,000 in KBC Lucky Draw, asking for ₹10,000 processing fee to release funds.",
        "payee_name": "KBC Winner Cell",
        "amount": "₹10,000.00",
        "channel": "P2P",
        "message": "Congratulations! You have won Rs 25 Lakhs in KBC Lucky Draw. Claim your prize money at http://kbc-reward.xyz",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Highly Suspicious",
        "explanation": "Unsolicited lottery winnings requiring upfront 'taxes' or 'fees' are classic advance-fee scams. Legitimate sweepstakes never require fee deposits via UPI.",
        "warning_indicators": ["Unsolicited lottery win", "Upfront fee demanded", "Unofficial URL"],
        "recommendation": "Block the sender. Never transfer processing fees for unexpected lottery prizes."
    },
    {
        "id": 8,
        "situation": "At 2:45 AM, an unknown contact who messaged you on social media asks for an immediate transfer of ₹4,500 for an 'emergency', promising to return it by morning.",
        "payee_name": "Unknown Social Media Contact",
        "amount": "₹4,500.00",
        "channel": "P2P",
        "message": "Urgent emergency right now please send",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Suspicious",
        "explanation": "Late-night transfers to unverified, newly added contacts accompanied by vague urgency cues carry elevated risk of social engineering or compromised accounts.",
        "warning_indicators": ["Off-peak night transaction", "Unverified new contact", "Urgency without verification"],
        "recommendation": "Call the contact directly on a known phone number to verify identity before transferring any funds."
    },
    {
        "id": 9,
        "situation": "You scan the UPI QR code on the bill presented by the waiter at a restaurant where you just had dinner with your family.",
        "payee_name": "Barbeque Delight Restaurant",
        "amount": "₹1,850.00",
        "channel": "P2M",
        "message": "Dinner bill settlement",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Safe",
        "explanation": "Paying an established dining or retail establishment directly for a matching bill amount during standard hours is standard verified P2M activity.",
        "warning_indicators": ["None (Routine restaurant bill payment)"],
        "recommendation": "Ensure the merchant name displayed on the payment screen matches the restaurant bill."
    },
    {
        "id": 10,
        "situation": "You receive an SMS: 'URGENT: Arrest warrant issued by Cyber Crime Cell regarding intercepted courier parcel. Pay ₹45,000 clearance penalty to avoid arrest.'",
        "payee_name": "Police Clearance Desk",
        "amount": "₹45,000.00",
        "channel": "P2P",
        "message": "Arrest warrant issued by Cyber Police regarding parcel seizure. Transfer clearance penalty within 2 hours.",
        "options": ["Safe", "Suspicious", "Highly Suspicious"],
        "correct_answer": "Highly Suspicious",
        "explanation": "Law enforcement agencies, courts, and police departments never issue arrest warrants via SMS or demand penalty payments via personal UPI accounts.",
        "warning_indicators": ["Digital arrest threat", "Impersonation of law enforcement", "Coercion into rapid payment"],
        "recommendation": "Do not pay. Disconnect, block the number, and report the extortion attempt to the National Cyber Crime Portal (1930)."
    }
]


def get_all_scenarios() -> List[Dict[str, Any]]:
    """Return catalog of all 10 curated scam scenarios."""
    return SCENARIOS_CATALOG


def get_scenario_by_id(scenario_id: str) -> Optional[Dict[str, Any]]:
    """Lookup a scenario by its unique identifier."""
    for s in SCENARIOS_CATALOG:
        if s["id"] == scenario_id:
            return s
    return None


def analyze_scenario(
    scenario_data: Dict[str, Any],
    detector: UPIFraudDetector,
    message_analyzer: MessageAnalyzer
) -> Dict[str, Any]:
    """
    Execute end-to-end evaluation of a scam scenario through actual fitted ML models.

    Args:
        scenario_data: Scenario dictionary from SCENARIOS_CATALOG.
        detector: Fitted UPIFraudDetector.
        message_analyzer: Fitted MessageAnalyzer.

    Returns:
        Dict[str, Any]: Model outputs, probabilities, risk tiers, and XAI attributions.
    """
    # 1. NLP Scam Message Analysis
    msg_analysis = message_analyzer.analyze_message(scenario_data.get("message_text", ""))
    msg_scam_prob = msg_analysis.get("scam_probability", 0.0)
    has_scam_message = 1 if (msg_analysis.get("is_scam", False) or msg_scam_prob >= 0.30) else 0

    # 2. Build Tabular Input for UPIFraudDetector
    tabular_input = {
        "transaction_amount": float(scenario_data["transaction_amount"]),
        "transaction_type": str(scenario_data["transaction_type"]).upper(),
        "transaction_hour": int(scenario_data["transaction_hour"]),
        "sender_transaction_count": int(scenario_data["sender_transaction_count"]),
        "receiver_age_days": int(scenario_data["receiver_age_days"]),
        "is_new_receiver": int(scenario_data["is_new_receiver"]),
        "location_mismatch": int(scenario_data["location_mismatch"]),
        "failed_attempts": int(scenario_data["failed_attempts"]),
        "device_change": int(scenario_data["device_change"]),
        "suspicious_message": has_scam_message
    }

    # 3. Model Inference via existing pipeline
    detection_res = detector.predict_transaction(tabular_input)

    # 4. Multi-Signal Fusion
    fraud_prob = detection_res["prediction"]["fraud_probability"]
    risk_category = detection_res["risk_assessment"]["risk_category"]
    risk_score = detection_res["risk_assessment"]["risk_score"]
    domain_override = detection_res["risk_assessment"]["domain_override_applied"]

    # If NLP triggered critical override (PIN theft, Trojan screen share), escalate
    if msg_analysis.get("domain_override_triggered", False):
        domain_override = True
        risk_category = "HIGH RISK"
        risk_score = max(95.0, risk_score)
        fraud_prob = max(0.95, fraud_prob)

    # Combine warning indicators
    combined_indicators = list(detection_res["risk_explanations"])
    if msg_analysis.get("reasons"):
        for r in msg_analysis["reasons"]:
            if r not in combined_indicators and "No social engineering" not in r:
                combined_indicators.append(f"Message Signal: {r}")

    return {
        "scenario_id": scenario_data["id"],
        "scenario_name": scenario_data["name"],
        "category": scenario_data["category"],
        "transaction_amount": scenario_data["transaction_amount"],
        "receiver_name": scenario_data["receiver_name"],
        "receiver_upi_id": scenario_data["receiver_upi_id"],
        "transaction_risk_probability": round(detection_res["prediction"]["fraud_probability"], 4),
        "message_scam_probability": round(msg_scam_prob, 4),
        "final_fraud_probability": round(fraud_prob, 4),
        "risk_category": risk_category,
        "risk_score": round(risk_score, 1),
        "domain_override": domain_override,
        "indicators": combined_indicators,
        "recommended_action": detection_res["risk_assessment"]["recommended_action"],
        "factors_increasing_risk": detection_res.get("factors_increasing_risk", []),
        "factors_decreasing_risk": detection_res.get("factors_decreasing_risk", []),
        "explainer_engine": detection_res.get("explainer_engine", "TreeSHAP"),
        "nlp_analysis": msg_analysis
    }


def compare_all_scenarios(
    detector: UPIFraudDetector,
    message_analyzer: MessageAnalyzer
) -> List[Dict[str, Any]]:
    """
    Run evaluation across all 10 scenarios and return a structured benchmark dataset.
    """
    results = []
    for sc in SCENARIOS_CATALOG:
        res = analyze_scenario(sc, detector, message_analyzer)
        results.append(res)
    return results


def evaluate_quiz_answer(
    question_id: int,
    user_answer: str
) -> Dict[str, Any]:
    """
    Validate a user's answer to a quiz challenge question and return feedback.

    Args:
        question_id: Integer ID of the question (1-10).
        user_answer: User's choice ('Safe', 'Suspicious', or 'Highly Suspicious').

    Returns:
        Dict[str, Any]: Outcome, correctness, explanation, and recommendations.
    """
    q = next((item for item in QUIZ_QUESTIONS if item["id"] == question_id), None)
    if not q:
        raise ValueError(f"Question with ID {question_id} not found.")

    is_correct = (user_answer.strip().lower() == q["correct_answer"].strip().lower())

    return {
        "question_id": question_id,
        "user_answer": user_answer,
        "correct_answer": q["correct_answer"],
        "is_correct": is_correct,
        "explanation": q["explanation"],
        "warning_indicators": q["warning_indicators"],
        "recommendation": q["recommendation"]
    }

