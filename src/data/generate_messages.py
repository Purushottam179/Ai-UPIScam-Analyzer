"""
Synthetic UPI & Financial Scam Message Dataset Generator.

Generates a realistic, domain-calibrated corpus of 6,000 SMS messages and payment requests:
- Legitimate bank alerts, routine P2P payment notes, legitimate OTPs, and merchant invoices.
- Phishing and social engineering attacks across 9 prevalent Indian cybercrime categories:
  (Fake KYC, Fake Cashback, Lottery Claims, Electricity Bill Threats, Fake Support,
   QR Code Scams, UPI PIN/OTP Theft, Suspicious Links/APKs, Urgent Impersonation).
"""

from pathlib import Path
import csv
import random
from typing import Dict, Any, List

BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_CSV = BASE_DIR / "data" / "raw" / "upi_scam_messages.csv"

RANDOM_SEED = 42
TOTAL_SAMPLES = 6000

# ------------------------------------------------------------------------------
# Template Banks
# ------------------------------------------------------------------------------

LEGIT_TEMPLATES = [
    # Bank debit / credit
    "Dear Customer, your A/c {acct} has been debited by Rs {amount} on {date} for UPI transfer to {merchant}. Ref No: {ref}. -{bank}",
    "Rs {amount} received in your A/c {acct} from {name} via UPI on {date}. Available Balance: Rs {bal}. -{bank}",
    "Alert: A/c {acct} debited for Rs {amount} towards UPI payment at {merchant} on {date}. If not done by you, call 1800-XXX-XXXX.",
    "Your payment of Rs {amount} to {merchant} via UPI ref {ref} was successful. Thank you for using {psp}.",
    # Real Authentication & Security
    "{otp} is your secret OTP for {purpose} on {bank} NetBanking. Do not share your OTP with anyone, including bank staff.",
    "{otp} is your verification code for logging into {psp}. Never share your OTP with anyone.",
    "Dear User, your UPI transaction limit has been reset successfully. Ref: {ref}.",
    # Routine P2P Notes
    "Payment for {note_desc}",
    "Split for {note_desc}",
    "Contribution for {note_desc} - Rs {amount}",
    "Thanks for {note_desc}! Sent via GPay",
    "Settling {note_desc} balance",
    # Service reminders
    "Your electricity bill of Rs {amount} for consumer no {consumer} is due on {due_date}. Pay securely on official portal or app.",
    "Reminder: Your mobile recharge of Rs {amount} will expire tomorrow. Visit your operator app to recharge."
]

SCAM_CATEGORIES_TEMPLATES = {
    "fake_kyc": [
        "Dear {bank} User, your account has been suspended! Update your PAN & KYC immediately to avoid permanent deactivation. Click: {link}",
        "URGENT: Your {psp} KYC is expired. Your wallet balance will be frozen within 24 hours. Complete verification now: {link}",
        "Dear customer, your bank NetBanking will be blocked today due to pending KYC. Download our official verification app: {link}",
        "SBI YONO Notice: Complete mandatory Aadhar KYC verification today to restore UPI transfer services. Visit: {link}"
    ],
    "fake_cashback": [
        "Congratulations! You have received a cashback reward of Rs {amount} in your {psp} wallet. Enter your UPI PIN to claim: {link}",
        "Credited! You won Rs {amount} scratch card reward from GooglePay. Click link and submit your UPI PIN to receive money: {link}",
        "Exclusive Diwali Cashback: Rs {amount} waiting in your UPI account. Claim now by entering your 6-digit PIN: {link}",
        "You have uncredited rewards of Rs {amount}! Tap here to accept collect request and get instant credit: {link}"
    ],
    "lottery_reward": [
        "KBC Lucky Draw 2026: Your mobile number has won Rs {big_amount} in Jio lottery! Call lottery officer {officer} at {phone} to claim.",
        "Congratulations! Selected for Tata Safari lucky winner contest. Pay Rs {amount} registration fee via UPI to claim car: {link}",
        "Mega Cash Prize: You have won Rs {big_amount} from International Promotion Board. Send Rs {amount} processing fee to upi id: {vpa}",
        "You are the 1st prize winner of Rs {big_amount}! Contact WhatsApp helpline {phone} immediately to verify identity."
    ],
    "electricity_bill": [
        "Dear Consumer, your electricity power supply will be DISCONNECTED tonight at 9:30 PM due to unpaid bill of Rs {amount}. Contact electricity officer at {phone} immediately.",
        "URGENT NOTICE: Power supply disconnection scheduled today. Call electricity officer at {phone} or update payment via: {link}",
        "State Electricity Board Alert: Your meter will be disconnected within 2 hours. Pay pending bill of Rs {amount} or call bill desk: {phone}",
        "Electricity disconnection warning! Previous bill Rs {amount} failed. Call divisional officer {phone} to prevent power cut."
    ],
    "fake_customer_support": [
        "GooglePay Support: Your refund of Rs {amount} is pending. Call customer care helpline {phone} to get money credited into bank.",
        "PhonePe Care: Failed transaction of Rs {amount} needs refund. Download AnyDesk / QuickSupport and connect with agent at {phone}.",
        "Paytm Customer Helpdesk: Account issue detected. Download remote app and call {phone} to unlock your wallet.",
        "Bank UPI Support: To resolve duplicate debit of Rs {amount}, click link and share screen with verification executive: {link}"
    ],
    "suspicious_qr_code": [
        "Scan this official QR code to receive Rs {amount} advance payment for your OLX listing directly into your bank.",
        "To receive Rs {amount} refund, scan the attached QR code and enter your UPI PIN. Funds will be credited instantly.",
        "Payment received! Please scan QR code to verify your account and accept incoming payment of Rs {amount}.",
        "Buyer has sent advance: Scan this merchant QR code to approve receipt of funds into your GooglePay account."
    ],
    "upi_pin_theft": [
        "Bank Security Alert: Suspicious transaction detected. Enter your UPI PIN on this portal to cancel unauthorized debit: {link}",
        "Verification needed: To confirm account ownership, please reply with your 6-digit UPI PIN and last 4 digits of card.",
        "RBI Verification: Submit your confidential UPI PIN to authenticate your account against cybercrime freeze: {link}",
        "To approve cancellation of transfer of Rs {amount}, enter your UPI PIN in the verification form: {link}"
    ],
    "suspicious_payment_link": [
        "India Post Notice: Your parcel {ref} could not be delivered due to address issue. Update address and pay Rs 25 re-delivery: {link}",
        "Income Tax Refund: Your tax refund of Rs {amount} is approved. Submit your bank details to claim: {link}",
        "E-Challan Alert: Unpaid traffic fine of Rs {amount} registered on vehicle. Pay immediately to avoid court summons: {link}",
        "Customs Clearance: Courier package detained at airport. Pay custom clearance fee of Rs {amount} immediately: {link}"
    ],
    "urgent_payment": [
        "EMERGENCY: I am in hospital with sudden medical emergency. Please send Rs {amount} urgently to my UPI: {vpa}. Will repay tomorrow.",
        "URGENT: Boss needs immediate payment of Rs {amount} for vendor gift cards. Send to {vpa} right now. Do not call.",
        "Urgent loan approval: Your personal loan of Rs 5,00,000 is approved. Transfer Rs {amount} file charge to {vpa} to disburse.",
        "Police notice: Digital arrest warrant issued in money laundering case. Connect on video call or transfer Rs {amount} bond fee to {vpa}."
    ]
}

# ------------------------------------------------------------------------------
# Entity Vocabularies
# ------------------------------------------------------------------------------
BANKS = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Bank", "PNB", "Bank of Baroda"]
PSPS = ["PhonePe", "GooglePay", "Paytm", "BHIM", "CRED"]
MERCHANTS = ["Zomato", "Swiggy", "Amazon", "Flipkart", "Uber", "Ola", "D-Mart", "Blinkit", "Zepto", "Apollo Pharmacy"]
NAMES = ["Rahul Sharma", "Amit Patel", "Pooja Verma", "Suresh Kumar", "Vikram Singh", "Priya Nair", "Sneha Joshi"]
PURPOSES = ["UPI registration", "NetBanking login", "adding beneficiary", "card transaction", "password reset"]
NOTE_DESCRIPTIONS = ["dinner", "groceries", "movie tickets", "flat rent", "cab ride", "weekend trip", "coffee", "birthday gift", "cricket booking"]

SUSPICIOUS_LINKS = [
    "http://bit.ly/sbi-yono-update",
    "http://tinyurl.com/kyc-portal-in",
    "http://sbi-netbanking-verify.xyz/login",
    "http://t.ly/phonepe-cashback-claim",
    "http://indiapost-parcels-track.top/update",
    "http://electricity-bill-desk.online/pay",
    "http://incometax-refund-gov.site/verify",
    "http://192.168.1.105:8080/yono.apk",
    "http://ngrok.io/sbi-auth",
    "http://paytm-security-center.tech/login"
]

PHONES = ["9876543210", "9811223344", "8800112233", "7011223344", "9988776655", "8123456789"]
VPAS = ["helpdesk-refund@okaxis", "support-billing@ybl", "officer-lottery@paytm", "disaster-fund@icici", "verification-pay@okhdfcbank"]


def generate_single_message(index: int, rng: random.Random) -> Dict[str, Any]:
    """Generate a single legitimate or scam message."""
    message_id = f"MSG_{index:06d}"

    # ~60% Legitimate, ~40% Scam distribution
    is_scam = 1 if rng.random() < 0.40 else 0

    if is_scam == 0:
        category = "legitimate"
        template = rng.choice(LEGIT_TEMPLATES)
        text = template.format(
            acct=f"XX{rng.randint(1000, 9999)}",
            amount=rng.choice([150, 250, 450, 800, 1200, 2500, 4500, 9000]),
            date=f"{rng.randint(1, 28):02d}-Nov-2026",
            merchant=rng.choice(MERCHANTS),
            ref=f"{rng.randint(100000000000, 999999999999)}",
            bank=rng.choice(BANKS),
            name=rng.choice(NAMES),
            bal=rng.randint(5000, 85000),
            psp=rng.choice(PSPS),
            otp=f"{rng.randint(100000, 999999)}",
            purpose=rng.choice(PURPOSES),
            note_desc=rng.choice(NOTE_DESCRIPTIONS),
            consumer=f"{rng.randint(10000000, 99999999)}",
            due_date=f"{rng.randint(15, 30):02d}-Nov"
        )
    else:
        category = rng.choice(list(SCAM_CATEGORIES_TEMPLATES.keys()))
        template = rng.choice(SCAM_CATEGORIES_TEMPLATES[category])
        text = template.format(
            bank=rng.choice(BANKS),
            psp=rng.choice(PSPS),
            link=rng.choice(SUSPICIOUS_LINKS),
            amount=rng.choice([499, 1420, 2500, 3999, 4999, 8500, 14500, 25000]),
            big_amount=rng.choice(["15,00,000", "25,00,000", "50,00,000"]),
            officer=rng.choice(["Rana Pratap Singh", "Rajesh Sharma", "Deepak Verma"]),
            phone=rng.choice(PHONES),
            vpa=rng.choice(VPAS),
            ref=f"IN{rng.randint(10000000, 99999999)}"
        )

    return {
        "message_id": message_id,
        "message_text": text,
        "message_category": category,
        "is_scam": is_scam
    }


def generate_scam_message_dataset(
    output_path: Path = OUTPUT_CSV,
    num_samples: int = TOTAL_SAMPLES,
    seed: int = RANDOM_SEED
) -> Dict[str, Any]:
    """Generate message dataset and write to CSV."""
    rng = random.Random(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    columns = ["message_id", "message_text", "message_category", "is_scam"]
    counts = {"legit": 0, "scam": 0, "categories": {}}

    with open(output_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()

        for i in range(1, num_samples + 1):
            row = generate_single_message(i, rng)
            if row["is_scam"] == 1:
                counts["scam"] += 1
            else:
                counts["legit"] += 1

            cat = row["message_category"]
            counts["categories"][cat] = counts["categories"].get(cat, 0) + 1

            writer.writerow(row)

    total = counts["legit"] + counts["scam"]
    scam_pct = round((counts["scam"] / total) * 100, 2)

    return {
        "output_path": str(output_path),
        "total_messages": total,
        "legit_count": counts["legit"],
        "scam_count": counts["scam"],
        "scam_percentage": scam_pct,
        "categories": counts["categories"]
    }


if __name__ == "__main__":
    print(f"Generating {TOTAL_SAMPLES} synthetic UPI scam and banking messages...")
    summary = generate_scam_message_dataset()
    print("Dataset generation complete!")
    print(f"Total: {summary['total_messages']:,} | Legit: {summary['legit_count']:,} | Scam: {summary['scam_count']:,} ({summary['scam_percentage']}%)")
    print("\nCategory Distribution:")
    for cat, count in summary["categories"].items():
        print(f"  - {cat:<24}: {count:,}")

