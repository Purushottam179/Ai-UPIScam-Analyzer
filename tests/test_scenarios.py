"""
Unit and Integration Tests for UPI Scam Scenario Simulator.

Verifies:
1. Scenario loading and completeness of the 10 threat categories.
2. Scenario input validation and schema correctness.
3. Integration with the behavioral fraud detection model.
4. Integration with the NLP scam message analyzer.
5. Cross-scenario comparison table generation.
6. Interactive quiz evaluation logic and answer checking.
"""

import pytest
from src.services.scenarios import (
    SCENARIOS_CATALOG,
    QUIZ_QUESTIONS,
    get_all_scenarios,
    get_scenario_by_id,
    analyze_scenario,
    compare_all_scenarios,
    evaluate_quiz_answer
)
from src.services.fraud_detector import UPIFraudDetector
from src.services.message_analyzer import MessageAnalyzer


@pytest.fixture
def engines():
    """Fixture providing initialized fraud detector and message analyzer engines."""
    detector = UPIFraudDetector()
    message_analyzer = MessageAnalyzer()
    return detector, message_analyzer


def test_scenarios_catalog_loading():
    """Verify that all 10 curated threat scenarios are loaded properly."""
    scenarios = get_all_scenarios()
    assert len(scenarios) == 10

    expected_ids = [f"scenario_{i:02d}" for i in range(1, 11)]
    loaded_ids = [s["id"] for s in scenarios]
    assert loaded_ids == expected_ids


def test_scenario_fields_validation():
    """Verify all scenarios contain necessary transaction fields and educational metadata."""
    required_fields = [
        "id", "name", "category", "description", "receiver_name",
        "receiver_upi_id", "transaction_amount", "transaction_type",
        "transaction_hour", "sender_transaction_count", "receiver_age_days",
        "is_new_receiver", "location_mismatch", "failed_attempts",
        "device_change", "message_text", "how_it_works",
        "why_people_fall_for_it", "warning_signs", "how_to_stay_protected"
    ]

    for s in SCENARIOS_CATALOG:
        for field in required_fields:
            assert field in s, f"Missing field '{field}' in scenario {s.get('id')}"
        assert s["transaction_amount"] > 0
        assert s["transaction_type"] in {"P2P", "P2M", "COLLECT_REQUEST"}
        assert 0 <= s["transaction_hour"] <= 23


def test_scenario_lookup_by_id():
    """Verify lookup helper retrieves the exact scenario by ID."""
    s = get_scenario_by_id("scenario_03")
    assert s is not None
    assert s["name"] == "Electricity Bill Payment Scam"

    missing = get_scenario_by_id("non_existent_id")
    assert missing is None


def test_fraud_model_and_nlp_integration(engines):
    """Verify analyze_scenario evaluates both behavioral ML and NLP text models."""
    detector, message_analyzer = engines
    sc = get_scenario_by_id("scenario_01")  # Fake customer care collect request

    result = analyze_scenario(sc, detector, message_analyzer)

    assert result["scenario_name"] == sc["name"]
    assert "transaction_risk_probability" in result
    assert "message_scam_probability" in result
    assert "final_fraud_probability" in result
    assert "risk_category" in result
    assert 0.0 <= result["final_fraud_probability"] <= 1.0
    assert result["risk_category"] in {"HIGH RISK", "MEDIUM RISK", "LOW RISK"}
    assert len(result["indicators"]) > 0


def test_scenario_comparison_generation(engines):
    """Verify compare_all_scenarios generates benchmark data for all 10 scenarios."""
    detector, message_analyzer = engines
    benchmark = compare_all_scenarios(detector, message_analyzer)

    assert len(benchmark) == 10
    for row in benchmark:
        assert "scenario_name" in row
        assert "transaction_risk_probability" in row
        assert "message_scam_probability" in row
        assert "risk_score" in row
        assert "risk_category" in row


def test_quiz_catalog_completeness():
    """Verify that 10 challenge questions are loaded with all options and explanations."""
    assert len(QUIZ_QUESTIONS) == 10
    for q in QUIZ_QUESTIONS:
        assert "id" in q
        assert "situation" in q
        assert "options" in q
        assert len(q["options"]) == 3
        assert "correct_answer" in q
        assert q["correct_answer"] in q["options"]
        assert "explanation" in q
        assert "recommendation" in q


def test_quiz_answer_evaluation_correct_and_incorrect():
    """Verify evaluate_quiz_answer accurately checks correct and incorrect answers."""
    # Question 1: QR code advance payment trap (Correct = 'Highly Suspicious')
    eval_correct = evaluate_quiz_answer(question_id=1, user_answer="Highly Suspicious")
    assert eval_correct["is_correct"] is True
    assert "explanation" in eval_correct
    assert "recommendation" in eval_correct

    eval_incorrect = evaluate_quiz_answer(question_id=1, user_answer="Safe")
    assert eval_incorrect["is_correct"] is False
    assert eval_incorrect["correct_answer"] == "Highly Suspicious"


def test_quiz_invalid_question_id():
    """Verify ValueError is raised for invalid question ID."""
    with pytest.raises(ValueError, match="not found"):
        evaluate_quiz_answer(question_id=999, user_answer="Safe")

