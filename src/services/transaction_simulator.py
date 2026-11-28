"""
Simulated UPI Transaction Stream Generator.

Generates fictional, synthetically parameterized UPI transactions with realistic
behavioral distributions and configurable fraud pattern injection for testing
and real-time monitoring demonstrations.
Decoupled from UI components to enable automated verification.
"""

from typing import Dict, Any, List, Optional
import random
from datetime import datetime, timedelta
import numpy as np


# Curated fictional receiver personas with realistic banking and threat profiles
FICTIONAL_LEGITIMATE_PROFILES = [
    {
        "name": "Aarav Sharma",
        "vpa": "aarav.sharma@oksbi",
        "type": "P2P",
        "is_new": 0,
        "age_days": 240,
        "message": "Dinner split"
    },
    {
        "name": "Priya Patel",
        "vpa": "priya.patel@okhdfcbank",
        "type": "P2P",
        "is_new": 0,
        "age_days": 180,
        "message": "Book sharing"
    },
    {
        "name": "Fresh Fruits & Veg Mart",
        "vpa": "freshfruits@icici",
        "type": "P2M",
        "is_new": 0,
        "age_days": 365,
        "message": "Weekly grocery payment"
    },
    {
        "name": "Quick Ride Rentals",
        "vpa": "quickride.transit@ybl",
        "type": "P2M",
        "is_new": 0,
        "age_days": 150,
        "message": "Daily cab fare"
    },
    {
        "name": "Rohan Deshmukh",
        "vpa": "rohan.d@oksbi",
        "type": "P2P",
        "is_new": 0,
        "age_days": 90,
        "message": "Movie tickets contribution"
    },
    {
        "name": "Apex Stationery & Books",
        "vpa": "apex.stores@axisbank",
        "type": "P2M",
        "is_new": 0,
        "age_days": 300,
        "message": "Office stationery"
    },
    {
        "name": "Kavita Rao",
        "vpa": "kavita.rao@paytm",
        "type": "P2P",
        "is_new": 0,
        "age_days": 120,
        "message": "Gift contribution"
    },
    {
        "name": "Chai Point Express",
        "vpa": "chaipoint@okhdfcbank",
        "type": "P2M",
        "is_new": 0,
        "age_days": 400,
        "message": "Morning beverage"
    },
    {
        "name": "Amitabh Verma",
        "vpa": "amitabh.v@oksbi",
        "type": "P2P",
        "is_new": 0,
        "age_days": 210,
        "message": "Weekend rental share"
    },
    {
        "name": "Metro Smart Card Recharge",
        "vpa": "metrocard@ybl",
        "type": "P2M",
        "is_new": 0,
        "age_days": 500,
        "message": "Transit pass monthly top-up"
    }
]

FICTIONAL_SUSPICIOUS_PROFILES = [
    {
        "name": "State Electricity Billing Support",
        "vpa": "elec.bill.clearance@paytm",
        "type": "COLLECT_REQUEST",
        "is_new": 1,
        "age_days": 3,
        "message": "URGENT: Electricity disconnected tonight if unpaid. Click to approve refund or pay"
    },
    {
        "name": "Lucky Spin Jackpot Rewards",
        "vpa": "luckyspin.promo@upi",
        "type": "COLLECT_REQUEST",
        "is_new": 1,
        "age_days": 5,
        "message": "Congratulations! You won ₹25,000 lottery. Approve collect request to credit prize"
    },
    {
        "name": "Fast Cash Personal Loan Agent",
        "vpa": "fastloan.processing@okaxis",
        "type": "P2P",
        "is_new": 1,
        "age_days": 8,
        "message": "Processing fee for urgent pre-approved instant loan"
    },
    {
        "name": "Telecom KYC Verification Desk",
        "vpa": "sim.kyc.verification@ybl",
        "type": "COLLECT_REQUEST",
        "is_new": 1,
        "age_days": 4,
        "message": "SIM blocked in 24 hours. Send ₹1 test collect request to complete KYC update"
    },
    {
        "name": "Customer Care Refund Department",
        "vpa": "refund.support.desk@paytm",
        "type": "COLLECT_REQUEST",
        "is_new": 1,
        "age_days": 2,
        "message": "E-commerce double debit refund. Approve collect request to receive credit"
    },
    {
        "name": "Crypto Bonus Global Desk",
        "vpa": "cryptobonus.vip@okaxis",
        "type": "P2P",
        "is_new": 1,
        "age_days": 6,
        "message": "Deposit margin to double your crypto wallet bonus immediately"
    }
]


class TransactionStreamSimulator:
    """
    Stateful generator for simulating realistic incoming UPI payment streams.
    Supports reproducible seeded randomization and multiple threat injection ratios.
    """

    def __init__(self, seed: Optional[int] = None, fraud_ratio: float = 0.15):
        """
        Initialize transaction stream generator.

        Args:
            seed (Optional[int]): Seed for deterministic random generation.
            fraud_ratio (float): Baseline probability (0.0 to 1.0) of generating a suspicious transaction.
        """
        self.initial_seed = seed
        self.fraud_ratio = min(max(float(fraud_ratio), 0.0), 1.0)
        self.rng = random.Random(seed)
        self.np_rng = np.random.RandomState(seed if seed is not None else None)
        self.sequence_counter = 1000
        self.clock = datetime.now()

    def reset(self, seed: Optional[int] = None) -> None:
        """
        Reset generator state and counter to initial or specified seed.

        Args:
            seed (Optional[int]): New seed. If None, uses initial_seed.
        """
        active_seed = seed if seed is not None else self.initial_seed
        self.rng = random.Random(active_seed)
        self.np_rng = np.random.RandomState(active_seed if active_seed is not None else None)
        self.sequence_counter = 1000
        self.clock = datetime.now()

    def generate_transaction(
        self,
        fraud_mode: str = "auto",
        time_offset_seconds: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Generate a single fictional UPI transaction.

        Args:
            fraud_mode (str): One of 'auto' (uses fraud_ratio), 'fraud' (guaranteed high risk),
                              or 'legitimate' (guaranteed routine safe profile).
            time_offset_seconds (Optional[int]): Seconds to advance internal clock. If None,
                                                 advances by 1 to 15 seconds.

        Returns:
            Dict[str, Any]: Dictionary containing all ML required features + transaction metadata.
        """
        self.sequence_counter += 1
        txn_id = f"SIM-TXN-{self.sequence_counter:05d}"

        # Advance simulated clock
        seconds_step = time_offset_seconds if time_offset_seconds is not None else self.rng.randint(1, 15)
        self.clock += timedelta(seconds=seconds_step)
        timestamp_str = self.clock.strftime("%Y-%m-%d %H:%M:%S")

        # Determine if this transaction should carry fraudulent patterns
        mode = fraud_mode.lower().strip()
        if mode == "fraud":
            is_fraud_scenario = True
        elif mode == "legitimate":
            is_fraud_scenario = False
        else:  # 'auto'
            is_fraud_scenario = (self.rng.random() < self.fraud_ratio)

        if is_fraud_scenario:
            profile = self.rng.choice(FICTIONAL_SUSPICIOUS_PROFILES)
            # High-value or outlier distribution
            amount = round(float(self.rng.choice([
                self.rng.uniform(3500.0, 9500.0),
                self.rng.uniform(10000.0, 35000.0),
                self.rng.uniform(4000.0, 15000.0)
            ])), 2)

            # High risk behavioral markers
            night_bias = self.rng.choice([True, False, False])
            tx_hour = self.rng.choice([0, 1, 2, 3, 4, 23]) if night_bias else self.clock.hour

            tx_count = self.rng.randint(6, 14)
            receiver_age = profile["age_days"]
            is_new_receiver = 1
            device_change = self.rng.choice([0, 1, 1])
            location_mismatch = self.rng.choice([0, 1, 1])
            failed_attempts = self.rng.choice([1, 2, 3])
            suspicious_message = 1 if profile["type"] == "COLLECT_REQUEST" or "KYC" in profile["name"] else self.rng.choice([0, 1])
            tx_type = profile["type"]

        else:
            profile = self.rng.choice(FICTIONAL_LEGITIMATE_PROFILES)
            # Standard routine amount distribution (mostly below 90th percentile threshold 3335.20)
            amount = round(float(self.rng.choice([
                self.rng.uniform(45.0, 850.0),
                self.rng.uniform(200.0, 2200.0),
                self.rng.uniform(500.0, 3100.0)
            ])), 2)

            # Legitimate routine markers
            tx_hour = self.clock.hour if (6 <= self.clock.hour <= 22) else self.rng.randint(8, 20)
            tx_count = self.rng.randint(1, 5)
            receiver_age = profile["age_days"]
            is_new_receiver = profile["is_new"]
            device_change = 0
            location_mismatch = 0
            failed_attempts = 0 if self.rng.random() > 0.10 else 1
            suspicious_message = 0
            tx_type = profile["type"]

        return {
            # Metadata fields (fictional)
            "transaction_id": txn_id,
            "timestamp": timestamp_str,
            "receiver_name": profile["name"],
            "receiver_upi_id": profile["vpa"],
            "payment_message": profile["message"],

            # 10 Required ML inputs for UPIFraudDetector
            "transaction_amount": amount,
            "transaction_type": tx_type,
            "transaction_hour": int(tx_hour),
            "sender_transaction_count": int(tx_count),
            "receiver_age_days": int(receiver_age),
            "is_new_receiver": int(is_new_receiver),
            "location_mismatch": int(location_mismatch),
            "failed_attempts": int(failed_attempts),
            "device_change": int(device_change),
            "suspicious_message": int(suspicious_message),
        }

    def generate_batch(
        self,
        batch_size: int = 5,
        fraud_mode: str = "auto"
    ) -> List[Dict[str, Any]]:
        """
        Generate a batch of fictional UPI transactions.

        Args:
            batch_size (int): Number of transactions to produce.
            fraud_mode (str): Generation mode ('auto', 'fraud', 'legitimate').

        Returns:
            List[Dict[str, Any]]: List of generated transaction dictionaries.
        """
        count = max(1, int(batch_size))
        return [self.generate_transaction(fraud_mode=fraud_mode) for _ in range(count)]

