"""
Unit and Integration Tests for Advanced Model Evaluation Module.

Verifies:
1. All 6 diagnostic evaluation charts are generated and non-empty.
2. The optimal decision threshold was selected and saved in metadata.
3. Confusion matrix components sum exactly to the holdout test size (5,000).
4. All calculated metrics (F1, Precision, Recall, Specificity, FPR, FNR) fall in valid ranges [0, 1].
5. The evaluation audit report exists and includes required financial risk analysis.
"""

from pathlib import Path
import json
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
FIGURES_DIR = BASE_DIR / "reports" / "figures"
REPORTS_DIR = BASE_DIR / "reports"
MODELS_DIR = BASE_DIR / "artifacts" / "models"
METADATA_PATH = MODELS_DIR / "model_metadata.json"
REPORT_PATH = REPORTS_DIR / "model_evaluation_report.txt"

EXPECTED_EVAL_FIGURES = [
    "confusion_matrix.png",
    "roc_curve.png",
    "precision_recall_curve.png",
    "model_comparison.png",
    "threshold_analysis.png",
    "feature_importance.png"
]


def test_all_evaluation_figures_exist():
    """Verify all 6 evaluation PNG charts are created and non-empty."""
    for fig_name in EXPECTED_EVAL_FIGURES:
        p = FIGURES_DIR / fig_name
        assert p.exists(), f"Evaluation figure missing: {fig_name}"
        assert p.stat().st_size > 5000, f"Evaluation figure '{fig_name}' appears corrupt or empty."


def test_optimal_threshold_is_valid():
    """Verify optimal threshold was saved and is a valid probability cutoff."""
    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    assert "optimal_threshold" in meta
    thresh = meta["optimal_threshold"]
    assert 0.10 <= thresh <= 0.90, f"Optimal threshold {thresh} is outside reasonable bounds."

    assert "optimal_evaluation_metrics" in meta
    opt_metrics = meta["optimal_evaluation_metrics"]
    assert opt_metrics["recall"] > 0.70, f"Recall too low: {opt_metrics['recall']}"
    assert opt_metrics["precision"] > 0.60, f"Precision too low: {opt_metrics['precision']}"


def test_confusion_matrix_sum():
    """Verify TN + FP + FN + TP sums exactly to 5,000 holdout test samples."""
    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    cm = meta["optimal_evaluation_metrics"]["confusion_matrix"]
    total = cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"]
    assert total == 5000, f"Expected 5,000 test predictions, got {total}"


def test_metric_bounds():
    """Verify all rate calculations lie strictly within [0, 1]."""
    with open(METADATA_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    opt = meta["optimal_evaluation_metrics"]
    for key in ["accuracy", "precision", "recall", "f1_score", "roc_auc", "pr_auc", "specificity", "fpr", "fnr"]:
        val = opt[key]
        assert 0.0 <= val <= 1.0, f"Metric '{key}' = {val} outside [0, 1]!"

    # Mathematical consistency checks
    assert abs((opt["specificity"] + opt["fpr"]) - 1.0) < 1e-3, "Specificity + FPR must equal 1.0"
    assert abs((opt["recall"] + opt["fnr"]) - 1.0) < 1e-3, "Recall + FNR must equal 1.0"


def test_evaluation_report_content():
    """Verify reports/model_evaluation_report.txt has required sections."""
    assert REPORT_PATH.exists(), "model_evaluation_report.txt missing!"
    content = REPORT_PATH.read_text(encoding="utf-8")

    assert "EXECUTIVE SUMMARY & MODEL CAPABILITIES" in content
    assert "PERFORMANCE COMPARISON: DEFAULT (0.50) VS OPTIMIZED THRESHOLD" in content
    assert "CONFUSION MATRIX ANALYSIS" in content
    assert "DIAGNOSTIC ERROR ANALYSIS PROFILE" in content


if __name__ == "__main__":
    pytest.main(["-v", __file__])

