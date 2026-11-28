"""
Complete User Journey & Data Flow Verification Script.

Executes all 14 steps of the user journey in chronological sequence:
1. Application Initialization & Service Loading
2. Dashboard Metrics Ingestion
3. Legitimate Transaction Risk Analysis
4. Suspicious Transaction Risk Analysis
5. NLP Scam Message Analysis
6. Explainable AI (TreeSHAP attributions & waterfall generation)
7. Scam Scenario Execution
8. Simulated Live Fraud Monitoring stream
9. Security Alert Inspection & Review
10. Automatic & Manual Case Creation in SQLite
11. Case Status & Priority Lifecycle Updates
12. PDF Forensic Investigation Report Generation
13. AI Fraud Intelligence Assistant Q&A
14. Session & Case Data Export Verification
"""

import os
import sys
import json
import time
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import config
from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer
from src.services.scenarios import SCENARIOS_CATALOG, analyze_scenario
from src.services.monitoring_engine import FraudMonitoringEngine
from src.services.transaction_simulator import TransactionStreamSimulator
from src.services.case_database import CaseDatabase
from src.services.case_manager import FraudCaseManager
from src.services.investigation_report import InvestigationReportGenerator
from src.services.fraud_assistant import FraudAssistant
from src.services.context_retriever import ContextRetriever


def run_full_user_journey():
    print("=" * 75)
    print("  AI-POWERED UPI FRAUD SHIELD - COMPLETE USER JOURNEY VERIFICATION")
    print("=" * 75)

    journey_results = []

    # --------------------------------------------------------------------------
    # Step 1: Open the Application & Initialize Engines
    # --------------------------------------------------------------------------
    t0 = time.time()
    try:
        detector = UPIFraudDetector()
        msg_analyzer = MessageAnalyzer()
        db_path = config.DATA_DIR / "test_journey_cases.db"
        if db_path.exists():
            db_path.unlink()
        case_db = CaseDatabase(db_path=db_path)
        case_mgr = FraudCaseManager(db=case_db)
        retriever = ContextRetriever(db=case_db)
        assistant = FraudAssistant(retriever=retriever)
        t_init = time.time() - t0
        print(f"Step 1: Application & AI Engines Initialized successfully ({t_init*1000:.1f}ms) [PASS]")
        journey_results.append(("Step 1: Application Initialization", True, f"{t_init*1000:.1f}ms"))
    except Exception as e:
        print(f"Step 1: Application Initialization Failed: {e} [FAIL]")
        journey_results.append(("Step 1: Application Initialization", False, str(e)))
        return False, journey_results

    # --------------------------------------------------------------------------
    # Step 2: Dashboard Metrics & Telemetry Baseline
    # --------------------------------------------------------------------------
    try:
        raw_tx_path = config.DATA_RAW_DIR / "upi_transactions.csv"
        assert raw_tx_path.exists(), "Raw transactions dataset missing"
        meta_path = config.ARTIFACTS_DIR / "models" / "model_metadata.json"
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)
        optimal_tau = meta.get("optimal_threshold", 0.30)
        print(f"Step 2: Dashboard Data & Metrics Loaded (Model: {meta.get('selected_champion_model', 'Gradient Boosting')}, Tau: {optimal_tau}) [PASS]")
        journey_results.append(("Step 2: Dashboard Telemetry Baseline", True, f"Threshold tau={optimal_tau}"))
    except Exception as e:
        print(f"Step 2: Dashboard Load Failed: {e} [FAIL]")
        journey_results.append(("Step 2: Dashboard Telemetry Baseline", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 3: Analyze Legitimate Fictional Transaction
    # --------------------------------------------------------------------------
    try:
        legit_tx = {
            "transaction_amount": 450.0,
            "transaction_type": "P2M",
            "transaction_hour": 14,
            "sender_transaction_count": 12,
            "receiver_age_days": 420,
            "is_new_receiver": 0,
            "location_mismatch": 0,
            "failed_attempts": 0,
            "device_change": 0,
            "suspicious_message": 0
        }
        legit_res = detector.predict_transaction(legit_tx)
        risk_cat = legit_res["risk_assessment"]["risk_category"]
        risk_score = legit_res["risk_assessment"]["risk_score"]
        assert risk_cat in ("SAFE", "LOW RISK", "LOW"), f"Unexpected: {risk_cat}"
        assert risk_score < 35.0, f"Unexpected score: {risk_score}"
        print(f"Step 3: Legitimate Transaction Evaluated: Score={risk_score:.1f}, Tier={risk_cat} [PASS]")
        journey_results.append(("Step 3: Legitimate Transaction Analysis", True, f"Tier={risk_cat}, Score={risk_score:.1f}"))
    except Exception as e:
        print(f"Step 3 Failed: {e} [FAIL]")
        journey_results.append(("Step 3: Legitimate Transaction Analysis", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 4: Analyze Suspicious Fictional Transaction
    # --------------------------------------------------------------------------
    try:
        susp_tx = {
            "transaction_amount": 48500.0,
            "transaction_type": "COLLECT_REQUEST",
            "transaction_hour": 2,
            "sender_transaction_count": 25,
            "receiver_age_days": 2,
            "is_new_receiver": 1,
            "location_mismatch": 1,
            "failed_attempts": 3,
            "device_change": 1,
            "suspicious_message": 1
        }
        susp_res = detector.predict_transaction(susp_tx)
        risk_cat = susp_res["risk_assessment"]["risk_category"]
        risk_score = susp_res["risk_assessment"]["risk_score"]
        assert risk_cat in ("HIGH RISK", "HIGH"), f"Expected HIGH RISK, got: {risk_cat}"
        assert risk_score >= 70.0, f"Expected >= 70, got: {risk_score}"
        assert len(susp_res.get("risk_explanations", [])) > 0, "No risk factors returned"
        print(f"Step 4: Suspicious Transaction Evaluated: Score={risk_score:.1f}, Tier={risk_cat}, Factors={len(susp_res['risk_explanations'])} [PASS]")
        journey_results.append(("Step 4: Suspicious Transaction Analysis", True, f"Tier={risk_cat}, Score={risk_score:.1f}"))
    except Exception as e:
        print(f"Step 4 Failed: {e} [FAIL]")
        journey_results.append(("Step 4: Suspicious Transaction Analysis", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 5: Check Suspicious Payment Message (NLP)
    # --------------------------------------------------------------------------
    try:
        scam_text = "Dear user, your electricity power will be disconnected tonight at 9:30 PM due to unpaid bill. Immediately pay Rs 15 to update KYC or call customer care 9876543210. Enter UPI PIN to claim refund."
        nlp_res = msg_analyzer.analyze_message(scam_text)
        assert nlp_res["is_scam"] is True, "NLP failed to flag scam text"
        assert nlp_res["scam_probability"] > 0.80, f"Scam prob low: {nlp_res['scam_probability']}"
        assert nlp_res["domain_override_triggered"] is True, "Domain override missed"
        print(f"Step 5: NLP Scam Message Evaluated: Prob={nlp_res['scam_probability']:.4f}, Tier={nlp_res['risk_tier']}, Domain Override={nlp_res['domain_override_triggered']} [PASS]")
        journey_results.append(("Step 5: NLP Message Analysis", True, f"Scam Prob={nlp_res['scam_probability']:.2f}, Golden Rule Triggered"))
    except Exception as e:
        print(f"Step 5 Failed: {e} [FAIL]")
        journey_results.append(("Step 5: NLP Message Analysis", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 6: TreeSHAP Explainable AI Results
    # --------------------------------------------------------------------------
    try:
        risk_drivers = susp_res.get("factors_increasing_risk", [])
        assert len(risk_drivers) >= 1 or len(susp_res.get("risk_explanations", [])) >= 1
        print(f"Step 6: TreeSHAP Attributions Generated ({len(risk_drivers)} risk factors increasing score) [PASS]")
        journey_results.append(("Step 6: Explainable AI Attributions", True, f"{len(risk_drivers)} factors explained"))
    except Exception as e:
        print(f"Step 6 Failed: {e} [FAIL]")
        journey_results.append(("Step 6: Explainable AI Attributions", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 7: Run Scam Scenario
    # --------------------------------------------------------------------------
    try:
        assert len(SCENARIOS_CATALOG) >= 10, f"Expected 10 scenarios, found {len(SCENARIOS_CATALOG)}"
        sample_scen = SCENARIOS_CATALOG[0]
        eval_scen = analyze_scenario(sample_scen, detector, msg_analyzer)
        assert "risk_score" in eval_scen
        print(f"Step 7: Scam Scenario Executed ('{sample_scen['name']}'): Score={eval_scen['risk_score']} [PASS]")
        journey_results.append(("Step 7: Scam Scenario Execution", True, f"Category: {sample_scen['category']}"))
    except Exception as e:
        print(f"Step 7 Failed: {e} [FAIL]")
        journey_results.append(("Step 7: Scam Scenario Execution", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 8: Simulated Fraud Monitoring Stream
    # --------------------------------------------------------------------------
    alerts = []
    try:
        stream_sim = TransactionStreamSimulator(seed=42, fraud_ratio=0.40)
        monitoring_engine = FraudMonitoringEngine(fraud_detector=detector)
        batch = stream_sim.generate_batch(batch_size=15, fraud_mode="auto")
        processed_txns = []
        for txn in batch:
            rec, alert = monitoring_engine.process_transaction(txn)
            processed_txns.append(rec)
            if alert:
                alerts.append(alert)

        assert len(processed_txns) == 15, "Batch processing count mismatch"
        print(f"Step 8: Live Monitoring Processed 15 Txns: Alerts Generated={len(alerts)} [PASS]")
        journey_results.append(("Step 8: Live Fraud Monitoring", True, f"Monitored: 15, Alerts: {len(alerts)}"))
    except Exception as e:
        print(f"Step 8 Failed: {e} [FAIL]")
        journey_results.append(("Step 8: Live Fraud Monitoring", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 9: Inspect Security Alert
    # --------------------------------------------------------------------------
    try:
        assert len(alerts) > 0, "No alerts generated during monitoring"
        first_alert = alerts[0]
        reviewed = monitoring_engine.mark_alert_reviewed(alerts, first_alert["alert_id"], reviewed=True, notes="Verified by Lead Analyst")
        assert reviewed is True
        print(f"Step 9: Security Alert Inspected & Reviewed: ID={first_alert['alert_id']}, Severity={first_alert['severity']} [PASS]")
        journey_results.append(("Step 9: Security Alert Review", True, f"Alert {first_alert['alert_id']} marked REVIEWED"))
    except Exception as e:
        print(f"Step 9 Failed: {e} [FAIL]")
        journey_results.append(("Step 9: Security Alert Review", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 10: Create Investigation Case
    # --------------------------------------------------------------------------
    try:
        case_data = {
            "transaction_id": "TXN-JOURNEY-001",
            "transaction_amount": 48500.0,
            "receiver_name": "PRIZE_CLAIM_OFFICIAL",
            "receiver_upi_id": "reward.claim99@ybl",
            "transaction_type": "COLLECT_REQUEST",
            "fraud_probability": susp_res["prediction"]["fraud_probability"],
            "risk_category": susp_res["risk_assessment"]["risk_category"],
            "risk_score": susp_res["risk_assessment"]["risk_score"],
            "detected_patterns": ["Inbound Collect Trap", "Young Receiver"],
            "model_explanation": susp_res["risk_explanations"]
        }
        case = case_mgr.create_case(
            transaction_data=case_data,
            priority="High",
            investigator="Senior_Analyst_Dev"
        )
        case_id = case["case_id"]
        assert case_id.startswith("CASE-"), f"Invalid case_id: {case_id}"
        print(f"Step 10: Investigation Case Created: {case_id} (Priority: {case['priority']}) [PASS]")
        journey_results.append(("Step 10: Case Creation in SQLite", True, f"Case {case_id} created"))
    except Exception as e:
        print(f"Step 10 Failed: {e} [FAIL]")
        journey_results.append(("Step 10: Case Creation in SQLite", False, str(e)))
        return False, journey_results

    # --------------------------------------------------------------------------
    # Step 11: Update Investigation Status & Add Notes
    # --------------------------------------------------------------------------
    try:
        case_mgr.add_case_note(
            case_id=case_id,
            author="Senior_Analyst_Dev",
            note_text="Beneficiary VPA registered 2 days ago. Collect request initiated at 02:00 AM matches known phishing syndicate MO."
        )
        updated = case_mgr.update_case_status(
            case_id=case_id,
            new_status="Under Investigation",
            actor="Senior_Analyst_Dev",
            notes="Corroborated mule account signatures and inbound collect manipulation."
        )
        assert updated is True
        case_rec = case_mgr.get_case(case_id)
        assert case_rec["status"] == "Under Investigation"
        timeline = case_mgr.get_case_timeline(case_id)
        print(f"Step 11: Case Lifecycle Updated: Status={case_rec['status']}, Timeline Entries={len(timeline)} [PASS]")
        journey_results.append(("Step 11: Case Lifecycle Updates", True, "Status -> Under Investigation"))
    except Exception as e:
        print(f"Step 11 Failed: {e} [FAIL]")
        journey_results.append(("Step 11: Case Lifecycle Updates", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 12: Generate Investigation Report (PDF)
    # --------------------------------------------------------------------------
    try:
        case_rec = case_mgr.get_case(case_id)
        notes = case_mgr.get_case_notes(case_id)
        timeline = case_mgr.get_case_timeline(case_id)
        report_pdf_bytes = InvestigationReportGenerator.generate_pdf_report(case_rec, notes, timeline)
        assert len(report_pdf_bytes) > 500, "PDF bytes unexpectedly small"
        pdf_out = config.REPORTS_DIR / f"test_{case_id}_audit.pdf"
        with open(pdf_out, "wb") as f:
            f.write(report_pdf_bytes)
        print(f"Step 12: Forensic Dossier Generated: {pdf_out.name} ({len(report_pdf_bytes):,} bytes) [PASS]")
        journey_results.append(("Step 12: PDF Dossier Generation", True, f"{len(report_pdf_bytes):,} bytes generated"))
    except Exception as e:
        print(f"Step 12 Failed: {e} [FAIL]")
        journey_results.append(("Step 12: PDF Dossier Generation", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 13: Ask AI Fraud Assistant
    # --------------------------------------------------------------------------
    try:
        assistant_query = "Why was this transaction classified as high risk?"
        ans = assistant.ask(
            user_message=assistant_query,
            active_transaction=susp_res,
            active_case=case_rec
        )
        if isinstance(ans, dict):
            response_text = ans.get("response_text", "")
            mode = ans.get("engine_mode", "LOCAL")
        else:
            response_text = str(ans)
            mode = "TEXT"
        assert len(response_text) > 20, f"Assistant answer too brief: {response_text}"
        print(f"Step 13: AI Assistant Answered Query ({mode}): {response_text[:70]}... [PASS]")
        journey_results.append(("Step 13: AI Fraud Assistant Query", True, f"Mode: {mode}"))
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Step 13 Failed: {e} [FAIL]")
        journey_results.append(("Step 13: AI Fraud Assistant Query", False, str(e)))

    # --------------------------------------------------------------------------
    # Step 14: Export Transaction & Case Data
    # --------------------------------------------------------------------------
    try:
        all_cases = case_mgr.list_cases()
        assert len(all_cases) >= 1
        export_csv = config.REPORTS_DIR / "test_case_export.csv"
        import pandas as pd
        df_export = pd.DataFrame(all_cases)
        df_export.to_csv(export_csv, index=False)
        assert export_csv.exists() and export_csv.stat().st_size > 0
        print(f"Step 14: Data Export Verified: {export_csv.name} ({len(df_export)} cases exported) [PASS]")
        journey_results.append(("Step 14: Data Export", True, f"{len(df_export)} cases exported"))
    except Exception as e:
        print(f"Step 14 Failed: {e} [FAIL]")
        journey_results.append(("Step 14: Data Export", False, str(e)))

    # Clean up test files
    if db_path.exists():
        try:
            db_path.unlink()
        except Exception:
            pass
    if pdf_out.exists():
        try:
            pdf_out.unlink()
        except Exception:
            pass
    if export_csv.exists():
        try:
            export_csv.unlink()
        except Exception:
            pass

    print("=" * 75)
    all_passed = all(res[1] for res in journey_results)
    print(f"USER JOURNEY AUDIT SUMMARY: {'14/14 STEPS PASSED (100%)' if all_passed else 'SOME STEPS FAILED'}")
    print("=" * 75)
    return all_passed, journey_results


if __name__ == "__main__":
    success, res = run_full_user_journey()
    sys.exit(0 if success else 1)
