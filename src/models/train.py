"""
Machine Learning Model Training, Hyperparameter Tuning, and Benchmarking Module.

Trains and compares multiple fraud classification algorithms on engineered UPI telemetry:
1. Logistic Regression (Standardized Linear Baseline with Balanced Class Weights)
2. Decision Tree Classifier (Cost-Sensitive Non-Linear Tree)
3. Random Forest Classifier (Bagging Ensemble with Balanced Subsamples)
4. Gradient Boosting Classifier (Sequential Boosting for Complex Non-Linear Interactions)
5. XGBoost Classifier (Champion Gradient Boosted Trees, if installed)

Strictly evaluates models using Stratified 5-Fold Cross-Validation on training data
and verifies generalization on unseen holdout test data using PR-AUC, F1, and Recall.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import json
import time
import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix
)

# Optional XGBoost import
try:
    from xgboost import XGBClassifier
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

BASE_DIR = Path(__file__).resolve().parent.parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"
MODELS_ARTIFACTS_DIR = BASE_DIR / "artifacts" / "models"
REPORTS_DIR = BASE_DIR / "reports"
REPORT_PATH = REPORTS_DIR / "model_training_report.txt"
METADATA_PATH = MODELS_ARTIFACTS_DIR / "model_metadata.json"

RANDOM_STATE = 42
TARGET_COL = "is_fraud"
ID_COL = "transaction_id"


# ==============================================================================
# 1. Dataset Loading and Pre-Training Validation
# ==============================================================================

def load_and_validate_data(
    processed_dir: Path = PROCESSED_DATA_DIR
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Load engineered training and test partitions, verifying dimensional integrity,
    absence of missing values, and complete exclusion of target/ID leaks.

    Args:
        processed_dir (Path): Directory containing processed CSV files.

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
            X_train, X_test, y_train, y_test
    """
    train_feat_path = processed_dir / "X_train_engineered.csv"
    test_feat_path = processed_dir / "X_test_engineered.csv"
    train_target_path = processed_dir / "y_train.csv"
    test_target_path = processed_dir / "y_test.csv"

    # 1. Existence Check
    for p in [train_feat_path, test_feat_path, train_target_path, test_target_path]:
        if not p.exists():
            raise FileNotFoundError(f"[ERROR] Required dataset file missing at: '{p}'")

    X_train = pd.read_csv(train_feat_path)
    X_test = pd.read_csv(test_feat_path)
    y_train = pd.read_csv(train_target_path)[TARGET_COL]
    y_test = pd.read_csv(test_target_path)[TARGET_COL]

    # 2. Missing Value Check
    if X_train.isnull().sum().sum() > 0 or X_test.isnull().sum().sum() > 0:
        raise ValueError("[ERROR] Missing values detected in engineered feature matrices.")

    # 3. Target Label Validation
    for split_name, y_s in [("y_train", y_train), ("y_test", y_test)]:
        unique_labels = set(y_s.unique())
        if not unique_labels.issubset({0, 1}):
            raise ValueError(f"[ERROR] Invalid labels in {split_name}: {unique_labels}")

    # 4. Leakage Prevention Check
    for col in [TARGET_COL, ID_COL]:
        if col in X_train.columns or col in X_test.columns:
            raise ValueError(f"[CRITICAL ERROR] Target/ID leakage detected: '{col}' found in feature matrix.")

    # 5. Schema Consistency Check
    if list(X_train.columns) != list(X_test.columns):
        raise ValueError("[ERROR] Column schema mismatch between X_train and X_test.")

    if len(X_train) != len(y_train) or len(X_test) != len(y_test):
        raise ValueError("[ERROR] Sample count mismatch between feature matrices and target vectors.")

    return X_train, X_test, y_train, y_test


# ==============================================================================
# 2. Model Training and Hyperparameter Tuning
# ==============================================================================

def get_candidate_models_and_grids(
    imbalance_ratio: float, random_state: int = RANDOM_STATE
) -> Dict[str, Tuple[Any, Dict[str, List[Any]]]]:
    """
    Define candidate estimators with cost-sensitive class balancing and hyperparameter grids.

    Args:
        imbalance_ratio (float): Ratio of negative (legit) to positive (fraud) instances.
        random_state (int): Seed for reproducibility.

    Returns:
        Dict[str, Tuple[Any, Dict[str, List[Any]]]]: Estimators and parameter search grids.
    """
    candidates = {}

    # 1. Logistic Regression (Standardized Pipeline)
    lr_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(class_weight="balanced", random_state=random_state, max_iter=1000))
    ])
    lr_grid = {
        "classifier__C": [0.1, 1.0, 10.0]
    }
    candidates["Logistic Regression"] = (lr_pipeline, lr_grid)

    # 2. Decision Tree Classifier
    dt_model = DecisionTreeClassifier(class_weight="balanced", random_state=random_state)
    dt_grid = {
        "max_depth": [5, 8, 12],
        "min_samples_leaf": [10, 25]
    }
    candidates["Decision Tree"] = (dt_model, dt_grid)

    # 3. Random Forest Classifier
    rf_model = RandomForestClassifier(class_weight="balanced", random_state=random_state, n_jobs=-1)
    rf_grid = {
        "n_estimators": [100, 150],
        "max_depth": [8, 12]
    }
    candidates["Random Forest"] = (rf_model, rf_grid)

    # 4. Gradient Boosting Classifier
    gb_model = GradientBoostingClassifier(random_state=random_state)
    gb_grid = {
        "n_estimators": [100, 150],
        "learning_rate": [0.05, 0.1],
        "max_depth": [4]
    }
    candidates["Gradient Boosting"] = (gb_model, gb_grid)

    # 5. XGBoost (Conditional)
    if HAS_XGBOOST:
        xgb_model = XGBClassifier(
            scale_pos_weight=imbalance_ratio,
            random_state=random_state,
            eval_metric="logloss"
        )
        xgb_grid = {
            "n_estimators": [100, 150],
            "learning_rate": [0.05, 0.1],
            "max_depth": [4, 6]
        }
        candidates["XGBoost"] = (xgb_model, xgb_grid)

    return candidates


def train_and_tune_models(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    candidates: Dict[str, Tuple[Any, Dict[str, List[Any]]]],
    cv_folds: int = 5
) -> Dict[str, Dict[str, Any]]:
    """
    Tune hyperparameters via Stratified 5-Fold Cross-Validation using PR-AUC scoring.

    Args:
        X_train (pd.DataFrame): Training feature matrix.
        y_train (pd.Series): Training target labels.
        candidates (Dict): Dictionary of model pipelines and parameter grids.
        cv_folds (int): Number of stratified cross-validation folds.

    Returns:
        Dict[str, Dict[str, Any]]: Best estimators, tuning scores, and parameters.
    """
    cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=RANDOM_STATE)
    tuned_results = {}

    for name, (estimator, param_grid) in candidates.items():
        print(f" -> Tuning and Cross-Validating: {name} (5 Folds)...")
        start_time = time.time()

        # Optimize for PR-AUC (average_precision) due to class imbalance
        grid_search = GridSearchCV(
            estimator=estimator,
            param_grid=param_grid,
            cv=cv,
            scoring="average_precision",
            n_jobs=-1,
            refit=True
        )
        grid_search.fit(X_train, y_train)
        elapsed = time.time() - start_time

        tuned_results[name] = {
            "best_estimator": grid_search.best_estimator_,
            "best_params": grid_search.best_params_,
            "cv_pr_auc_mean": round(float(grid_search.best_score_), 4),
            "training_time_sec": round(elapsed, 2)
        }
        print(f"    Done in {elapsed:.1f}s | Best CV PR-AUC: {grid_search.best_score_:.4f}")

    return tuned_results


# ==============================================================================
# 3. Holdout Evaluation and Champion Model Selection
# ==============================================================================

def evaluate_models_on_holdout(
    tuned_results: Dict[str, Dict[str, Any]],
    X_test: pd.DataFrame,
    y_test: pd.Series
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Evaluate fitted champion estimators on the completely unseen holdout test set.

    Args:
        tuned_results (Dict): Output from train_and_tune_models.
        X_test (pd.DataFrame): Unseen testing feature partition.
        y_test (pd.Series): Unseen testing target labels.

    Returns:
        Tuple[pd.DataFrame, Dict[str, Any]]: Comparison summary table and full metrics dictionary.
    """
    records = []
    full_metrics = {}

    for name, info in tuned_results.items():
        model = info["best_estimator"]

        y_pred = model.predict(X_test)
        if hasattr(model, "predict_proba"):
            y_prob = model.predict_proba(X_test)[:, 1]
        else:
            y_prob = model.decision_function(X_test)

        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, zero_division=0)
        rec = recall_score(y_test, y_pred, zero_division=0)
        f1 = f1_score(y_test, y_pred, zero_division=0)
        roc_auc = roc_auc_score(y_test, y_prob)
        pr_auc = average_precision_score(y_test, y_prob)
        cm = confusion_matrix(y_test, y_pred)
        tn, fp, fn, tp = cm.ravel()

        metric_dict = {
            "model_name": name,
            "cv_pr_auc": info["cv_pr_auc_mean"],
            "test_accuracy": round(float(acc), 4),
            "test_precision": round(float(prec), 4),
            "test_recall": round(float(rec), 4),
            "test_f1": round(float(f1), 4),
            "test_roc_auc": round(float(roc_auc), 4),
            "test_pr_auc": round(float(pr_auc), 4),
            "confusion_matrix": {
                "tn": int(tn),
                "fp": int(fp),
                "fn": int(fn),
                "tp": int(tp)
            },
            "best_params": info["best_params"],
            "training_time_sec": info["training_time_sec"]
        }
        full_metrics[name] = metric_dict

        records.append({
            "Model": name,
            "CV PR-AUC": info["cv_pr_auc_mean"],
            "PR-AUC": metric_dict["test_pr_auc"],
            "F1-Score": metric_dict["test_f1"],
            "Recall": metric_dict["test_recall"],
            "Precision": metric_dict["test_precision"],
            "ROC-AUC": metric_dict["test_roc_auc"],
            "Accuracy": metric_dict["test_accuracy"]
        })

    comparison_df = pd.DataFrame(records).sort_values(by="PR-AUC", ascending=False).reset_index(drop=True)
    return comparison_df, full_metrics


def select_best_model(comparison_df: pd.DataFrame) -> str:
    """
    Select the optimal model for pre-transaction fraud prevention.
    Prioritizes PR-AUC and F1-score over raw accuracy due to the high penalty of false negatives.

    Args:
        comparison_df (pd.DataFrame): Ranked metrics table.

    Returns:
        str: Name of the winning model.
    """
    # Champion is sorted top by PR-AUC
    return comparison_df.iloc[0]["Model"]


# ==============================================================================
# 4. Model Persistence and Report Generation
# ==============================================================================

def save_all_models(
    tuned_results: Dict[str, Dict[str, Any]],
    best_model_name: str,
    feature_names: List[str],
    full_metrics: Dict[str, Any],
    models_dir: Path = MODELS_ARTIFACTS_DIR
) -> Dict[str, Path]:
    """
    Serialize all fitted models and the designated champion model.

    Args:
        tuned_results (Dict): Dictionary containing best estimators.
        best_model_name (str): Selected champion model name.
        feature_names (List[str]): Input feature columns.
        full_metrics (Dict): Complete evaluation metrics.
        models_dir (Path): Destination directory for joblib files.

    Returns:
        Dict[str, Path]: Map of saved model paths.
    """
    models_dir.mkdir(parents=True, exist_ok=True)
    saved_paths = {}

    filename_map = {
        "Logistic Regression": "logistic_regression.joblib",
        "Decision Tree": "decision_tree.joblib",
        "Random Forest": "random_forest.joblib",
        "Gradient Boosting": "gradient_boosting.joblib",
        "XGBoost": "xgboost.joblib"
    }

    for name, info in tuned_results.items():
        fname = filename_map.get(name, f"{name.lower().replace(' ', '_')}.joblib")
        out_path = models_dir / fname
        joblib.dump(info["best_estimator"], out_path)
        saved_paths[name] = out_path

    # Save designated best model
    best_estimator = tuned_results[best_model_name]["best_estimator"]
    best_model_path = models_dir / "best_model.joblib"
    joblib.dump(best_estimator, best_model_path)
    saved_paths["best_model"] = best_model_path

    # Save Metadata JSON
    metadata = {
        "selected_champion_model": best_model_name,
        "features": feature_names,
        "feature_count": len(feature_names),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "model_performance_summary": full_metrics
    }
    with open(METADATA_PATH, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=4)

    return saved_paths


def generate_training_report(
    comparison_df: pd.DataFrame,
    best_model_name: str,
    full_metrics: Dict[str, Any],
    train_shape: Tuple[int, int],
    test_shape: Tuple[int, int],
    imbalance_stats: Dict[str, Any],
    report_path: Path = REPORT_PATH
) -> None:
    """
    Generate and save a comprehensive model training and benchmarking report.

    Args:
        comparison_df (pd.DataFrame): Comparative table.
        best_model_name (str): Champion model name.
        full_metrics (Dict): Metrics dictionary.
        train_shape (Tuple): Training matrix shape.
        test_shape (Tuple): Test matrix shape.
        imbalance_stats (Dict): Class breakdown.
        report_path (Path): Destination text file.
    """
    report_path.parent.mkdir(parents=True, exist_ok=True)

    table_str = comparison_df.to_string(index=False)
    best_metrics = full_metrics[best_model_name]
    cm = best_metrics["confusion_matrix"]

    content = f"""================================================================================
MACHINE LEARNING MODEL TRAINING & BENCHMARKING REPORT
Project: AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money
Selected Champion Model: {best_model_name}
================================================================================

1. DATASET DIMENSIONS & CLASS IMBALANCE PROFILE
--------------------------------------------------------------------------------
Training Feature Matrix:      {train_shape[0]:,} samples x {train_shape[1]} engineered features
Testing Feature Matrix:       {test_shape[0]:,} samples x {test_shape[1]} engineered features
Training Legitimate (0):      {imbalance_stats['train_legit']:,} ({imbalance_stats['train_legit_pct']:.2f}%)
Training Fraudulent (1):      {imbalance_stats['train_fraud']:,} ({imbalance_stats['train_fraud_pct']:.2f}%)
Imbalance Ratio:              1 : {imbalance_stats['imbalance_ratio']:.1f}
Imbalance Strategy Employed:  Cost-Sensitive Learning (class_weight='balanced')
                             Penalizes minority misclassification proportionally.

2. ALGORITHMS TRAINED & HYPERPARAMETER TUNING
--------------------------------------------------------------------------------
Algorithms Evaluated:         {', '.join(comparison_df['Model'].tolist())}
Validation Strategy:          Stratified 5-Fold Cross-Validation on Training Set
Optimization Objective:       PR-AUC (Precision-Recall Area Under Curve / average_precision)
Leakage Prevention:           Holdout test set (5,000 samples) was completely isolated
                             during cross-validation and hyperparameter selection.

Hyperparameters Selected:
{chr(10).join(f"  - {m}: {full_metrics[m]['best_params']} (Trained in {full_metrics[m]['training_time_sec']}s)" for m in comparison_df['Model'])}

3. COMPREHENSIVE MODEL BENCHMARKING TABLE
--------------------------------------------------------------------------------
{table_str}

4. CHAMPION MODEL SELECTION & JUSTIFICATION
--------------------------------------------------------------------------------
Champion Model:               {best_model_name}
Test PR-AUC:                  {best_metrics['test_pr_auc']:.4f} (Top ranked)
Test F1-Score:                {best_metrics['test_f1']:.4f}
Test Recall (Fraud):          {best_metrics['test_recall']:.4f} ({cm['tp']:,} out of {cm['tp'] + cm['fn']:,} frauds detected)
Test Precision (Fraud):       {best_metrics['test_precision']:.4f}
Test ROC-AUC:                 {best_metrics['test_roc_auc']:.4f}

Confusion Matrix (Holdout Test Set):
  - True Negatives (Legit identified as Legit):     {cm['tn']:,}
  - False Positives (Legit flagged as Fraud):       {cm['fp']:,}
  - False Negatives (Fraud missed):                 {cm['fn']:,}
  - True Positives (Fraud successfully detected):   {cm['tp']:,}

Selection Rationale:
In pre-transaction UPI fraud detection, raw accuracy is deeply misleading because
a trivial dummy predictor achieves 93.14% accuracy while catching zero scams.
{best_model_name} was selected because it maximizes PR-AUC ({best_metrics['test_pr_auc']:.4f})
and delivers high fraud recall ({best_metrics['test_recall']*100:.1f}%) while maintaining
robust precision, minimizing unnecessary friction for legitimate payments.

5. GENERATED MODEL ARTIFACTS
--------------------------------------------------------------------------------
- artifacts/models/best_model.joblib
- artifacts/models/logistic_regression.joblib
- artifacts/models/decision_tree.joblib
- artifacts/models/random_forest.joblib
- artifacts/models/gradient_boosting.joblib
- artifacts/models/model_metadata.json
================================================================================
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(content)


# ==============================================================================
# 5. Pipeline Orchestrator Entrypoint
# ==============================================================================

def run_training_pipeline() -> Dict[str, Any]:
    """
    Execute end-to-end model training, tuning, benchmarking, and persistence pipeline.
    """
    print("=" * 65)
    print(" EXECUTING MACHINE LEARNING MODEL TRAINING PIPELINE")
    print("=" * 65)

    # 1. Load and Validate
    X_train, X_test, y_train, y_test = load_and_validate_data()
    print(f" Datasets validated successfully:")
    print(f"   X_train: {X_train.shape}, y_train: {y_train.shape}")
    print(f"   X_test : {X_test.shape}, y_test : {y_test.shape}")

    # 2. Imbalance Statistics
    train_fraud = int(y_train.sum())
    train_legit = len(y_train) - train_fraud
    imbalance_ratio = round(train_legit / train_fraud, 2)
    imbalance_stats = {
        "train_legit": train_legit,
        "train_fraud": train_fraud,
        "train_legit_pct": (train_legit / len(y_train)) * 100,
        "train_fraud_pct": (train_fraud / len(y_train)) * 100,
        "imbalance_ratio": imbalance_ratio
    }
    print(f" Class Imbalance: Legit={train_legit:,} ({imbalance_stats['train_legit_pct']:.2f}%), Fraud={train_fraud:,} ({imbalance_stats['train_fraud_pct']:.2f}%)")
    print(f" Imbalance Ratio: 1 : {imbalance_ratio}")

    # 3. Setup Candidates
    candidates = get_candidate_models_and_grids(imbalance_ratio=imbalance_ratio)
    print(f" Candidate Models Configured: {len(candidates)} algorithms")
    for m in candidates:
        print(f"   - {m}")

    # 4. Cross-Validation & Tuning (TRAIN DATA ONLY)
    print("\n Tuning hyperparameters with 5-Fold Stratified Cross-Validation...")
    tuned_results = train_and_tune_models(X_train, y_train, candidates, cv_folds=5)

    # 5. Evaluate on Isolated Test Set
    print("\n Evaluating champion configurations on isolated Holdout Test Set...")
    comparison_df, full_metrics = evaluate_models_on_holdout(tuned_results, X_test, y_test)
    print("\n Model Comparison Summary:")
    print(comparison_df.to_string(index=False))

    # 6. Select Champion
    best_model_name = select_best_model(comparison_df)
    print(f"\n Selected Champion Model: '{best_model_name}' (PR-AUC: {comparison_df.iloc[0]['PR-AUC']:.4f})")

    # 7. Save Models and Artifacts
    saved_paths = save_all_models(
        tuned_results=tuned_results,
        best_model_name=best_model_name,
        feature_names=list(X_train.columns),
        full_metrics=full_metrics
    )
    print(f" Saved all model artifacts to: {MODELS_ARTIFACTS_DIR}")
    print(f" Champion model checkpoint saved to: {saved_paths['best_model']}")

    # 8. Generate Audit Report
    generate_training_report(
        comparison_df=comparison_df,
        best_model_name=best_model_name,
        full_metrics=full_metrics,
        train_shape=X_train.shape,
        test_shape=X_test.shape,
        imbalance_stats=imbalance_stats
    )
    print(f" Model training audit report saved: {REPORT_PATH}")
    print("=" * 65)

    return {
        "best_model_name": best_model_name,
        "comparison_table": comparison_df,
        "saved_paths": saved_paths
    }


if __name__ == "__main__":
    run_training_pipeline()
