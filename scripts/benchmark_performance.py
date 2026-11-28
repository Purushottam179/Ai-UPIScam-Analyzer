"""
Performance Benchmarking Suite for AI-Powered UPI Fraud Detection System.

Measures actual empirical timings for:
1. Module and Application Startup / Import latency.
2. Raw Dataset Ingestion and Validation latency across sizes.
3. Model Artifact Deserialization latency.
4. Single Transaction ML Inference latency (P50, P90, P95, P99).
5. Batch ML Inference Scalability (1, 10, 50, 100, 500, 1000).
6. NLP Scam Message Analysis latency across message lengths.
7. SQLite Database Operations (Insert, Query, Update, Timeline, Filter).
8. Dashboard Summary and Visualization Generation latency.
"""

import time
import os
import sys
import gc
import json
import statistics
from datetime import datetime
from pathlib import Path
import pandas as pd
import numpy as np

# Ensure project root in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))


def measure_startup_imports():
    print("[1/8] Measuring Module Import & Startup Latency...")
    timings = {}

    modules_to_test = [
        ("Core Pandas & NumPy", "import numpy; import pandas"),
        ("Scikit-Learn & Joblib", "import sklearn; import joblib"),
        ("SHAP Explainer Module", "from src.explainability.shap_explainer import UPIExplainer"),
        ("Fraud Detector Service", "from src.services.fraud_detector import UPIFraudDetector"),
        ("Message Analyzer Service", "from src.services.message_analyzer import MessageAnalyzer"),
        ("Case Database Service", "from src.services.case_database import CaseDatabase"),
        ("Case Manager Service", "from src.services.case_manager import FraudCaseManager"),
        ("Monitoring Engine Service", "from src.services.monitoring_engine import FraudMonitoringEngine"),
        ("AI Assistant Service", "from src.services.fraud_assistant import FraudAssistant"),
        ("Streamlit UI Modules", "from src.ui.dashboard import load_dataset_summary; from src.ui.sidebar import render_sidebar")
    ]

    for label, stmt in modules_to_test:
        # Run isolated timing via exec
        t0 = time.perf_counter()
        exec(stmt, globals())
        elapsed_ms = (time.perf_counter() - t0) * 1000
        timings[label] = round(elapsed_ms, 2)

    return timings


def measure_dataset_loading():
    print("[2/8] Measuring Dataset Ingestion & Validation Latency...")
    from src.data.load_data import load_raw_transactions, validate_dataset_schema

    raw_path = BASE_DIR / "data" / "raw" / "upi_transactions.csv"
    msg_path = BASE_DIR / "data" / "raw" / "upi_scam_messages.csv"

    results = {}

    # 1. 25,000 Transactions Dataset
    runs = []
    for _ in range(5):
        gc.collect()
        t0 = time.perf_counter()
        df_tx = load_raw_transactions(raw_path, verbose=False)
        runs.append((time.perf_counter() - t0) * 1000)
    results["25,000 UPI Transactions (2.4 MB)"] = {
        "mean_ms": round(statistics.mean(runs), 2),
        "std_ms": round(statistics.stdev(runs), 2),
        "min_ms": round(min(runs), 2),
        "max_ms": round(max(runs), 2),
        "rows": len(df_tx),
        "throughput_rows_sec": round(len(df_tx) / (statistics.mean(runs) / 1000), 0)
    }

    # 2. 6,000 Scam Messages Dataset
    runs_msg = []
    for _ in range(5):
        gc.collect()
        t0 = time.perf_counter()
        df_msg = pd.read_csv(msg_path)
        runs_msg.append((time.perf_counter() - t0) * 1000)
    results["6,000 Scam Messages (1.1 MB)"] = {
        "mean_ms": round(statistics.mean(runs_msg), 2),
        "std_ms": round(statistics.stdev(runs_msg), 2),
        "min_ms": round(min(runs_msg), 2),
        "max_ms": round(max(runs_msg), 2),
        "rows": len(df_msg),
        "throughput_rows_sec": round(len(df_msg) / (statistics.mean(runs_msg) / 1000), 0)
    }

    # 3. Scalability with synthetic subsets (1k, 5k, 10k, 25k, 50k)
    subsets = {}
    base_df = df_tx.copy()
    for size in [1000, 5000, 10000, 25000]:
        sample = base_df.sample(n=size, replace=True, random_state=42)
        t0 = time.perf_counter()
        _ = validate_dataset_schema(sample)
        subsets[f"{size:,} rows validation"] = round((time.perf_counter() - t0) * 1000, 2)
    results["schema_validation_subsets"] = subsets

    return results


def measure_model_loading():
    print("[3/8] Measuring Model Artifact Loading Latency...")
    import joblib

    model_dir = BASE_DIR / "artifacts" / "models"
    art_dir = BASE_DIR / "artifacts"

    artifacts = [
        ("Gradient Boosting Champion (best_model.joblib)", model_dir / "best_model.joblib"),
        ("Feature Engineering Transformer (feature_engineering.joblib)", art_dir / "feature_engineering.joblib"),
        ("NLP Model Bundle (message_model.joblib)", model_dir / "message_model.joblib"),
        ("Model Metadata JSON (model_metadata.json)", model_dir / "model_metadata.json")
    ]

    timings = {}
    for name, path in artifacts:
        runs = []
        for _ in range(5):
            gc.collect()
            t0 = time.perf_counter()
            if path.suffix == ".json":
                with open(path, "r", encoding="utf-8") as f:
                    _ = json.load(f)
            else:
                _ = joblib.load(path)
            runs.append((time.perf_counter() - t0) * 1000)

        file_size_kb = round(path.stat().st_size / 1024, 1)
        timings[name] = {
            "size_kb": file_size_kb,
            "mean_ms": round(statistics.mean(runs), 2),
            "min_ms": round(min(runs), 2),
            "max_ms": round(max(runs), 2)
        }

    return timings


def measure_transaction_inference():
    print("[4/8] Measuring Single Transaction ML Inference Latency...")
    from src.services.fraud_detector import UPIFraudDetector

    detector = UPIFraudDetector()

    sample_txn = {
        "transaction_amount": 14500.0,
        "transaction_type": "COLLECT_REQUEST",
        "transaction_hour": 22,
        "sender_transaction_count": 9,
        "receiver_age_days": 4,
        "is_new_receiver": 1,
        "location_mismatch": 1,
        "failed_attempts": 2,
        "device_change": 1,
        "suspicious_message": 1
    }

    # Warmup
    for _ in range(10):
        _ = detector.predict_transaction(sample_txn)

    # 100 benchmark iterations
    latencies = []
    for _ in range(100):
        t0 = time.perf_counter()
        _ = detector.predict_transaction(sample_txn)
        latencies.append((time.perf_counter() - t0) * 1000)

    latencies.sort()
    n = len(latencies)

    results = {
        "iterations": n,
        "mean_ms": round(statistics.mean(latencies), 3),
        "std_ms": round(statistics.stdev(latencies), 3),
        "median_ms": round(statistics.median(latencies), 3),
        "p90_ms": round(latencies[int(n * 0.90)], 3),
        "p95_ms": round(latencies[int(n * 0.95)], 3),
        "p99_ms": round(latencies[int(n * 0.99)], 3),
        "min_ms": round(min(latencies), 3),
        "max_ms": round(max(latencies), 3),
        "throughput_tx_sec": round(1000.0 / statistics.mean(latencies), 1)
    }

    return results


def measure_batch_scalability():
    print("[5/8] Measuring Batch Inference Scalability...")
    from src.services.fraud_detector import UPIFraudDetector

    detector = UPIFraudDetector()

    sample_txn = {
        "transaction_amount": 2500.0,
        "transaction_type": "P2P",
        "transaction_hour": 15,
        "sender_transaction_count": 3,
        "receiver_age_days": 180,
        "is_new_receiver": 0,
        "location_mismatch": 0,
        "failed_attempts": 0,
        "device_change": 0,
        "suspicious_message": 0
    }

    batch_sizes = [1, 10, 50, 100, 500, 1000]
    scalability = {}

    for size in batch_sizes:
        batch = [sample_txn.copy() for _ in range(size)]
        t0 = time.perf_counter()
        for txn in batch:
            _ = detector.predict_transaction(txn)
        total_time_ms = (time.perf_counter() - t0) * 1000
        per_item_ms = total_time_ms / size
        throughput = round(size / (total_time_ms / 1000), 1)

        scalability[f"Batch Size {size}"] = {
            "total_ms": round(total_time_ms, 2),
            "per_txn_ms": round(per_item_ms, 3),
            "throughput_tx_sec": throughput
        }

    return scalability


def measure_message_analysis():
    print("[6/8] Measuring NLP Message Analysis Latency...")
    from src.services.message_analyzer import MessageAnalyzer

    analyzer = MessageAnalyzer()

    test_messages = {
        "Short Benign Note (25 chars)": "Dinner pizza split share",
        "Medium Phishing Lure (145 chars)": (
            "Dear customer your power disconnected tonight at 9:30 PM due to pending electricity bill Rs. 14,500. Call 9876543210 immediately."
        ),
        "Long Coercive SMS (350 chars)": (
            "CONGRATULATIONS! Your mobile number won Rs 25,00,000 in KBC Lucky Draw 2026. "
            "To claim your cash prize directly in your account visit http://kbc-reward-claim.xyz and enter your 6-digit UPI PIN. "
            "Failure to claim within 24 hours will result in automatic forfeiture of your reward and transfer to government reserve."
        )
    }

    results = {}
    for name, text in test_messages.items():
        # Warmup
        for _ in range(5):
            _ = analyzer.analyze_message(text)

        runs = []
        for _ in range(50):
            t0 = time.perf_counter()
            _ = analyzer.analyze_message(text)
            runs.append((time.perf_counter() - t0) * 1000)

        runs.sort()
        results[name] = {
            "char_length": len(text),
            "mean_ms": round(statistics.mean(runs), 3),
            "median_ms": round(statistics.median(runs), 3),
            "p95_ms": round(runs[int(len(runs) * 0.95)], 3),
            "throughput_msgs_sec": round(1000.0 / statistics.mean(runs), 1)
        }

    return results


def measure_database_performance():
    print("[7/8] Measuring SQLite Database Transaction Latency...")
    from src.services.case_database import CaseDatabase
    from src.services.case_manager import FraudCaseManager

    db = CaseDatabase(":memory:")
    manager = FraudCaseManager(db)

    results = {}

    # 1. Single Case Insertion
    insert_runs = []
    for i in range(50):
        t0 = time.perf_counter()
        cid = manager.create_case_from_transaction(
            transaction_id=f"TXN_BENCH_{i:04d}",
            amount=500.0 + i * 100,
            transaction_type="P2P" if i % 2 == 0 else "COLLECT_REQUEST",
            receiver_name=f"Merchant {i}",
            receiver_upi_id=f"merchant_{i}@upi",
            fraud_probability=0.35 + (i % 50) * 0.01,
            risk_category="HIGH RISK" if i % 3 == 0 else "SUSPICIOUS",
            risk_score=60.0 + i * 0.5
        )
        insert_runs.append((time.perf_counter() - t0) * 1000)

    results["Single Case Insertion"] = {
        "iterations": 50,
        "mean_ms": round(statistics.mean(insert_runs), 3),
        "median_ms": round(statistics.median(insert_runs), 3),
        "min_ms": round(min(insert_runs), 3),
        "max_ms": round(max(insert_runs), 3)
    }

    # 2. Case Retrieval by ID
    query_id_runs = []
    for i in range(50):
        t0 = time.perf_counter()
        _ = db.get_case(f"CASE-{datetime.now().strftime('%Y%m%d')}-{i+1:04d}")
        query_id_runs.append((time.perf_counter() - t0) * 1000)

    results["Case Query by Primary Key (Indexed)"] = {
        "iterations": 50,
        "mean_ms": round(statistics.mean(query_id_runs), 3),
        "median_ms": round(statistics.median(query_id_runs), 3)
    }

    # 3. Case Retrieval by Transaction ID (Indexed)
    query_tx_runs = []
    for i in range(50):
        t0 = time.perf_counter()
        _ = db.get_case_by_transaction_id(f"TXN_BENCH_{i:04d}")
        query_tx_runs.append((time.perf_counter() - t0) * 1000)

    results["Case Query by Transaction ID (Indexed)"] = {
        "iterations": 50,
        "mean_ms": round(statistics.mean(query_tx_runs), 3),
        "median_ms": round(statistics.median(query_tx_runs), 3)
    }

    # 4. Filtered List Query (Status / Priority)
    list_runs = []
    for _ in range(50):
        t0 = time.perf_counter()
        _ = db.list_cases(status="Open", priority="Critical")
        list_runs.append((time.perf_counter() - t0) * 1000)

    results["Filtered Multi-Row Query (Across 50 cases)"] = {
        "iterations": 50,
        "mean_ms": round(statistics.mean(list_runs), 3),
        "median_ms": round(statistics.median(list_runs), 3)
    }

    # 5. Status & Priority Update with Timeline Audit
    update_runs = []
    for i in range(25):
        cid = f"CASE-{datetime.now().strftime('%Y%m%d')}-{i+1:04d}"
        t0 = time.perf_counter()
        manager.update_case_status(cid, "Under Investigation", actor="Benchmarker", notes="Performance test run.")
        update_runs.append((time.perf_counter() - t0) * 1000)

    results["Case Status Update with Timeline Write"] = {
        "iterations": 25,
        "mean_ms": round(statistics.mean(update_runs), 3),
        "median_ms": round(statistics.median(update_runs), 3)
    }

    # 6. Add Investigator Note
    note_runs = []
    for i in range(25):
        cid = f"CASE-{datetime.now().strftime('%Y%m%d')}-{i+1:04d}"
        t0 = time.perf_counter()
        manager.add_case_note(cid, f"Benchmarked analytical note payload #{i}", author="Benchmarker")
        note_runs.append((time.perf_counter() - t0) * 1000)

    results["Investigator Note Logging with Timeline Write"] = {
        "iterations": 25,
        "mean_ms": round(statistics.mean(note_runs), 3),
        "median_ms": round(statistics.median(note_runs), 3)
    }

    return results


def measure_dashboard_rendering():
    print("[8/8] Measuring Dashboard KPI Summary & Figure Generation Latency...")
    from src.ui.dashboard import load_dataset_summary
    from src.ui.components import apply_dark_theme_to_figure
    import plotly.graph_objects as go

    # 1. Summary loader
    runs_summary = []
    for _ in range(10):
        t0 = time.perf_counter()
        _ = load_dataset_summary()
        runs_summary.append((time.perf_counter() - t0) * 1000)

    # 2. Donut Chart Construction & Theming
    runs_donut = []
    for _ in range(10):
        t0 = time.perf_counter()
        fig = go.Figure(data=[go.Pie(labels=["Safe", "Suspicious", "Fraud"], values=[16870, 6414, 1716], hole=0.6)])
        apply_dark_theme_to_figure(fig)
        runs_donut.append((time.perf_counter() - t0) * 1000)

    # 3. Bar Chart Construction & Theming
    runs_bar = []
    for _ in range(10):
        t0 = time.perf_counter()
        fig = go.Figure(data=[go.Bar(x=["P2P", "P2M", "COLLECT"], y=[4.1, 2.8, 18.2])])
        apply_dark_theme_to_figure(fig)
        runs_bar.append((time.perf_counter() - t0) * 1000)

    return {
        "Cached Dataset Summary Extraction": {
            "mean_ms": round(statistics.mean(runs_summary), 3),
            "median_ms": round(statistics.median(runs_summary), 3)
        },
        "Donut Risk Chart Construction & Dark Theming": {
            "mean_ms": round(statistics.mean(runs_donut), 3),
            "median_ms": round(statistics.median(runs_donut), 3)
        },
        "Bar Fraud Rate Chart Construction & Dark Theming": {
            "mean_ms": round(statistics.mean(runs_bar), 3),
            "median_ms": round(statistics.median(runs_bar), 3)
        }
    }


def main():
    print("=" * 70)
    print(" AI-POWERED UPI FRAUD DETECTION SYSTEM: PERFORMANCE BENCHMARK SUITE")
    print("=" * 70)

    startup_timings = measure_startup_imports()
    dataset_timings = measure_dataset_loading()
    model_timings = measure_model_loading()
    txn_inference = measure_transaction_inference()
    batch_scalability = measure_batch_scalability()
    message_timings = measure_message_analysis()
    db_timings = measure_database_performance()
    dash_timings = measure_dashboard_rendering()

    full_results = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "environment": {
            "python_version": sys.version.split()[0],
            "os": sys.platform
        },
        "startup_imports": startup_timings,
        "dataset_loading": dataset_timings,
        "model_loading": model_timings,
        "transaction_inference": txn_inference,
        "batch_scalability": batch_scalability,
        "message_analysis": message_timings,
        "database_operations": db_timings,
        "dashboard_rendering": dash_timings
    }

    out_json = BASE_DIR / "reports" / "performance_benchmark_results.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(full_results, f, indent=2)

    print("\n" + "=" * 70)
    print(f" Benchmark Complete! Raw metrics saved to: {out_json}")
    print("=" * 70)
    print(f" Summary Highlights:")
    print(f"  * Single Txn Inference Mean : {txn_inference['mean_ms']} ms ({txn_inference['throughput_tx_sec']} tx/sec)")
    print(f"  * P95 Inference Latency     : {txn_inference['p95_ms']} ms")
    print(f"  * 25k Txn Ingestion Mean    : {dataset_timings['25,000 UPI Transactions (2.4 MB)']['mean_ms']} ms")
    print(f"  * Medium Phishing NLP Mean  : {message_timings['Medium Phishing Lure (145 chars)']['mean_ms']} ms")
    print(f"  * SQLite Case Insertion Mean: {db_timings['Single Case Insertion']['mean_ms']} ms")
    print("=" * 70)


if __name__ == "__main__":
    main()
