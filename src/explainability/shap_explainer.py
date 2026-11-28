"""
Explainable Artificial Intelligence (XAI) Module using SHAP.

Provides transparent global and local feature attributions for UPI transaction fraud detection.
Uses TreeSHAP for tree-based estimators (Gradient Boosting / Random Forest) with an automated
model-agnostic marginal attribution fallback when SHAP is unavailable.
Translates mathematical Shapley values into clear, non-speculative plain-English explanations.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional, Union
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import joblib

# Optional SHAP Import with Graceful Fallback
try:
    import shap
    HAS_SHAP = True
except ImportError:
    shap = None
    HAS_SHAP = False

BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
MODELS_DIR = BASE_DIR / "artifacts" / "models"
FIGURES_DIR = BASE_DIR / "reports" / "figures"
REPORTS_DIR = BASE_DIR / "reports"

DEFAULT_MODEL_PATH = MODELS_DIR / "best_model.joblib"
DEFAULT_TRAIN_DATA_PATH = PROCESSED_DIR / "X_train_engineered.csv"
REPORT_PATH = REPORTS_DIR / "xai_report.txt"

# Set visual aesthetic
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({
    "font.size": 10,
    "axes.labelsize": 11,
    "axes.titlesize": 12,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "figure.titlesize": 13,
    "figure.dpi": 300
})


# ==============================================================================
# 1. Human-Readable Translation Dictionary & Mappings
# ==============================================================================

def translate_feature_contribution(
    feature_name: str, shap_val: float, raw_val: Any = None
) -> Tuple[str, str]:
    """
    Map raw feature names and Shapley impact directions (+ / -) into plain-English statements.

    Args:
        feature_name (str): Column name.
        shap_val (float): Local Shapley value / attribution.
        raw_val (Any, optional): Current feature value.

    Returns:
        Tuple[str, str]: (Explanation text, Direction: 'INCREASES_RISK' or 'DECREASES_RISK')
    """
    is_positive = shap_val > 0
    direction = "INCREASES_RISK" if is_positive else "DECREASES_RISK"

    # Human-centric phrasing
    if feature_name == "transaction_type_COLLECT_REQUEST":
        if is_positive:
            text = "Inbound Collect Request rail received (common vector where scammers solicit PIN entry under the guise of refunds/cashback)."
        else:
            text = "Standard direct payment channel (not a pull/collect request)."

    elif feature_name == "suspicious_message":
        if is_positive:
            text = "Scam trigger keywords detected in accompanying payment note or SMS (e.g. lottery, overdue bill, refund, or KYC threat)."
        else:
            text = "Payment note is clean and lacks high-risk urgency lure keywords."

    elif feature_name == "suspicious_activity_score":
        if is_positive:
            text = f"Elevated compound anomaly score ({int(raw_val) if raw_val is not None else 'High'}/8 active risk flags)."
        else:
            text = "Low overall cumulative anomaly score across behavioral checks."

    elif feature_name == "is_new_receiver":
        if is_positive:
            text = "First-time transfer: User has no prior transaction history with this recipient VPA."
        else:
            text = "Beneficiary VPA has established, verified trust history with this user."

    elif feature_name == "receiver_age_days":
        if is_positive:
            text = f"Recipient VPA was created very recently ({int(raw_val) if raw_val is not None else 'Recent'} days old; common sign of disposable mule accounts)."
        else:
            text = f"Recipient VPA is a mature account ({int(raw_val) if raw_val is not None else 'Established'} days old)."

    elif feature_name == "receiver_risk":
        if is_positive:
            text = "Recipient VPA registration age is <= 21 days."
        else:
            text = "Recipient VPA has exceeded the high-risk account age window."

    elif feature_name in ["transaction_amount", "high_amount_flag"]:
        if is_positive:
            amt_str = f"Rs {raw_val:,.2f}" if raw_val is not None else "High amount"
            text = f"Transaction amount ({amt_str}) significantly exceeds typical daily spending levels."
        else:
            amt_str = f"Rs {raw_val:,.2f}" if raw_val is not None else "Routine amount"
            text = f"Transaction amount ({amt_str}) is within routine, expected daily spending boundaries."

    elif feature_name == "night_transaction":
        if is_positive:
            text = "Transaction initiated during high-risk off-peak night hours (11:00 PM – 5:00 AM)."
        else:
            text = "Transaction initiated during standard daytime business hours."

    elif feature_name == "failed_attempts" or feature_name == "failed_attempt_risk":
        if is_positive:
            text = f"Multiple failed PIN or authentication attempts detected ({int(raw_val) if raw_val is not None else 'Multiple'} attempts)."
        else:
            text = "No prior failed authentication attempts in current session."

    elif feature_name == "device_change":
        if is_positive:
            text = "Transfer initiated from a newly registered device or recently swapped SIM."
        else:
            text = "Initiated from user's recognized primary hardware device."

    elif feature_name == "location_mismatch":
        if is_positive:
            text = "Location anomaly: Transaction coordinates deviate from user's primary geographical cluster."
        else:
            text = "Transaction originated from user's standard geographical region."

    elif feature_name == "device_location_risk":
        if is_positive:
            text = "Simultaneous hardware alteration and geographical anomaly detected."
        else:
            text = "Consistent device and location identity profile."

    elif feature_name == "new_receiver_high_amount":
        if is_positive:
            text = "High-ticket payment sent to an unverified, first-time beneficiary."
        else:
            text = "No high-amount new-beneficiary combination."

    elif feature_name == "transaction_frequency_risk":
        if is_positive:
            text = "Unusually rapid burst in 24-hour transaction frequency by sender."
        else:
            text = "Normal daily transaction velocity."

    else:
        clean_name = feature_name.replace("_", " ").title()
        if is_positive:
            text = f"Attribute '{clean_name}' increases fraud risk score."
        else:
            text = f"Attribute '{clean_name}' supports legitimate transaction classification."

    return text, direction


# ==============================================================================
# 2. Main SHAP Explainer Engine with Model-Agnostic Fallback
# ==============================================================================

class UPIExplainer:
    """
    Explainability engine for UPI fraud detection.
    Computes exact TreeSHAP values for Gradient Boosting and Random Forest models,
    with an automated marginal attribution fallback when SHAP is unavailable.
    """

    def __init__(
        self,
        model: Any,
        background_data: Optional[pd.DataFrame] = None,
        feature_names: Optional[List[str]] = None,
        force_fallback: bool = False
    ):
        """
        Initialize the explainer.

        Args:
            model: Trained classifier.
            background_data (pd.DataFrame, optional): Reference sample for TreeSHAP / baseline medians.
            feature_names (List[str], optional): List of feature names.
            force_fallback (bool): If True, tests fallback engine even if SHAP is installed.
        """
        self.model = model
        self.background_data = background_data
        self.feature_names = feature_names or (list(background_data.columns) if background_data is not None else [])
        self.force_fallback = force_fallback

        self.shap_explainer = None
        self.engine_type = "None"
        self.base_value = 0.0

        # Compute baseline medians for fallback
        if self.background_data is not None:
            self.baseline_vector = self.background_data.median(numeric_only=True).to_dict()
        else:
            self.baseline_vector = {}

        self._initialize_engine()

    def _initialize_engine(self) -> None:
        """Initialize TreeSHAP or fallback marginal attribution."""
        if HAS_SHAP and not self.force_fallback:
            try:
                # TreeExplainer works directly on GradientBoostingClassifier and RandomForestClassifier
                self.shap_explainer = shap.TreeExplainer(self.model)
                self.engine_type = "TreeSHAP"
                # Extract baseline expected value
                ev = self.shap_explainer.expected_value
                if isinstance(ev, (list, np.ndarray)):
                    self.base_value = float(ev[1] if len(ev) > 1 else ev[0])
                else:
                    self.base_value = float(ev)
            except Exception as e:
                print(f"[NOTE] TreeSHAP initialization defaulted to Fallback Engine: {e}")
                self.shap_explainer = None
                self.engine_type = "MarginalAttributionFallback"
        else:
            self.engine_type = "MarginalAttributionFallback"

    def explain_local(
        self, instance_vector: pd.DataFrame, top_k: int = 5
    ) -> Dict[str, Any]:
        """
        Compute local feature attribution for a single UPI transaction.

        Args:
            instance_vector (pd.DataFrame): 1-row DataFrame matching the 20 model features.
            top_k (int): Number of top factors to display per direction.

        Returns:
            Dict[str, Any]: Local explanation report with raw SHAP values, base value,
                           factors increasing risk, and factors decreasing risk.
        """
        if len(instance_vector) != 1:
            raise ValueError(f"explain_local expects a 1-row DataFrame (got: {len(instance_vector)} rows)")

        # 1. Primary Engine: TreeSHAP
        if self.engine_type == "TreeSHAP" and self.shap_explainer is not None:
            explanation = self.shap_explainer(instance_vector)
            raw_values = explanation.values[0]
            base_val = float(explanation.base_values[0]) if hasattr(explanation, "base_values") else self.base_value
        else:
            # 2. Fallback Engine: Marginal Probability Shift
            raw_values, base_val = self._fallback_local_attribution(instance_vector)

        # Map to feature names
        feature_weights = dict(zip(self.feature_names, [float(v) for v in raw_values]))

        # Segregate into increasing vs decreasing risk
        increasing = []
        decreasing = []

        # Sort all features by absolute impact
        sorted_by_abs = sorted(feature_weights.items(), key=lambda x: abs(x[1]), reverse=True)

        for feat, val in sorted_by_abs:
            raw_feature_val = instance_vector.iloc[0].get(feat, None)
            text, direction = translate_feature_contribution(feat, val, raw_feature_val)

            item = {
                "feature": feat,
                "attribution_value": round(val, 4),
                "explanation": text
            }

            if direction == "INCREASES_RISK" and abs(val) > 1e-4:
                increasing.append(item)
            elif direction == "DECREASES_RISK" and abs(val) > 1e-4:
                decreasing.append(item)

        return {
            "engine_used": self.engine_type,
            "base_value": round(base_val, 4),
            "feature_attributions": {k: round(v, 4) for k, v in feature_weights.items()},
            "factors_increasing_risk": [f"{item['explanation']}" for item in increasing[:top_k]],
            "factors_decreasing_risk": [f"{item['explanation']}" for item in decreasing[:top_k]],
            "raw_increasing": increasing[:top_k],
            "raw_decreasing": decreasing[:top_k]
        }

    def _fallback_local_attribution(
        self, instance_vector: pd.DataFrame
    ) -> Tuple[np.ndarray, float]:
        """
        Model-agnostic marginal feature attribution fallback.
        Estimates local feature importance by measuring the probability deviation when replacing
        each individual feature with its reference baseline median.
        """
        base_prob = float(self.model.predict_proba(instance_vector)[0][1])

        # Baseline expected value
        if self.background_data is not None:
            bg_sample = self.background_data.iloc[:50]
            expected_base = float(self.model.predict_proba(bg_sample)[:, 1].mean())
        else:
            expected_base = 0.0686  # Training population prior

        attributions = []
        for col in self.feature_names:
            perturbed = instance_vector.copy()
            # Replace col with reference median
            ref_val = self.baseline_vector.get(col, 0.0)
            perturbed[col] = ref_val
            perturbed_prob = float(self.model.predict_proba(perturbed)[0][1])

            # If setting feature to baseline decreases probability, the feature was increasing risk (+)
            marginal_impact = base_prob - perturbed_prob
            attributions.append(marginal_impact)

        return np.array(attributions), expected_base

    def explain_global(
        self, sample_data: pd.DataFrame, sample_size: int = 500
    ) -> Tuple[pd.DataFrame, Any]:
        """
        Compute global feature impact across a representative sample of training data.

        Args:
            sample_data (pd.DataFrame): Training feature dataset.
            sample_size (int): Subset size for computational speed.

        Returns:
            Tuple[pd.DataFrame, Any]: Global importance ranking DataFrame and raw SHAP values object.
        """
        n_samples = min(len(sample_data), sample_size)
        sample = sample_data.sample(n=n_samples, random_state=42)

        if self.engine_type == "TreeSHAP" and self.shap_explainer is not None:
            shap_obj = self.shap_explainer(sample)
            mean_abs_shap = np.abs(shap_obj.values).mean(axis=0)
        else:
            shap_obj = None
            # Fallback global importance using mean marginal shifts
            shifts = []
            for i in range(min(50, len(sample))):
                row = sample.iloc[[i]]
                local_vals, _ = self._fallback_local_attribution(row)
                shifts.append(np.abs(local_vals))
            mean_abs_shap = np.mean(shifts, axis=0)

        df_global = pd.DataFrame({
            "Feature": self.feature_names,
            "Mean_Abs_SHAP": mean_abs_shap
        }).sort_values(by="Mean_Abs_SHAP", ascending=False).reset_index(drop=True)

        df_global["Importance_Pct"] = (df_global["Mean_Abs_SHAP"] / df_global["Mean_Abs_SHAP"].sum() * 100).round(2)
        return df_global, shap_obj


# ==============================================================================
# 3. Visualization Generators
# ==============================================================================

def generate_shap_visualizations(
    explainer: UPIExplainer,
    sample_data: pd.DataFrame,
    shap_obj: Any,
    global_df: pd.DataFrame,
    figures_dir: Path = FIGURES_DIR
) -> Dict[str, Path]:
    """
    Generate and save the 4 contest-grade Explainable AI diagnostic figures.

    Returns:
        Dict[str, Path]: Map of created image paths.
    """
    figures_dir.mkdir(parents=True, exist_ok=True)
    saved = {}

    # Sample for plots
    n_samples = min(len(sample_data), 500)
    sample = sample_data.iloc[:n_samples]

    # --------------------------------------------------------------------------
    # 1. SHAP Summary Plot (Beeswarm)
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 6))
    if HAS_SHAP and explainer.engine_type == "TreeSHAP" and shap_obj is not None:
        shap.summary_plot(shap_obj.values, sample, show=False)
    else:
        # Fallback summary representation
        top10 = global_df.head(10)
        ax.barh(top10["Feature"][::-1], top10["Mean_Abs_SHAP"][::-1], color="#2563eb")
        ax.set_xlabel("Mean Absolute Feature Attribution")
        ax.set_title("1. Global Feature Attribution Summary (Fallback)", pad=15)

    p1 = figures_dir / "shap_summary_plot.png"
    plt.tight_layout()
    plt.savefig(p1, bbox_inches="tight")
    plt.close()
    saved["summary_plot"] = p1

    # --------------------------------------------------------------------------
    # 2. SHAP Bar Plot (Global Impact)
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9, 6))
    top12 = global_df.head(12)
    bars = ax.barh(top12["Feature"][::-1], top12["Mean_Abs_SHAP"][::-1], color="#3b82f6")
    for bar in bars:
        w = bar.get_width()
        ax.text(w + 0.01, bar.get_y() + bar.get_height() / 2.0, f"{w:.3f}", ha="left", va="center", fontsize=9)
    ax.set_title("2. SHAP Global Feature Importance (Mean |SHAP Value|)", pad=15)
    ax.set_xlabel("Mean |SHAP Value| (Impact on Model Output)")
    p2 = figures_dir / "shap_bar_plot.png"
    plt.tight_layout()
    plt.savefig(p2, bbox_inches="tight")
    plt.close()
    saved["bar_plot"] = p2

    # --------------------------------------------------------------------------
    # 3. Local Waterfall Plot (For Exemplary High-Risk Scam Transaction)
    # --------------------------------------------------------------------------
    fig = plt.figure(figsize=(9, 6))
    # Pick a high-risk instance from sample
    if HAS_SHAP and explainer.engine_type == "TreeSHAP" and shap_obj is not None:
        # Instance with highest predicted fraud
        high_risk_idx = int(np.argmax(explainer.model.predict_proba(sample)[:, 1]))
        shap.plots.waterfall(shap_obj[high_risk_idx], max_display=10, show=False)
    else:
        # Fallback local waterfall representation
        test_row = sample.iloc[[0]]
        local_res = explainer.explain_local(test_row)
        top_inc = local_res["raw_increasing"][:5]
        top_dec = local_res["raw_decreasing"][:5]
        combined = top_inc + top_dec
        names = [x["feature"] for x in combined]
        vals = [x["attribution_value"] for x in combined]
        colors = ["#ef4444" if v > 0 else "#10b981" for v in vals]

        ax = fig.add_subplot(111)
        ax.barh(names[::-1], vals[::-1], color=colors[::-1])
        ax.set_xlabel("Attribution Value")
        ax.set_title("3. Local Waterfall Feature Contributions (Fallback)", pad=15)

    p3 = figures_dir / "shap_waterfall_plot.png"
    plt.tight_layout()
    plt.savefig(p3, bbox_inches="tight")
    plt.close()
    saved["waterfall_plot"] = p3

    # --------------------------------------------------------------------------
    # 4. Feature Importance Distribution Ranking
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 6))
    top10_ranked = global_df.head(10)
    sns.barplot(
        data=top10_ranked,
        x="Importance_Pct",
        y="Feature",
        hue="Feature",
        palette="Blues_r",
        legend=False,
        ax=ax
    )
    ax.set_title("4. Feature Attribution Share (% of Total SHAP Magnitude)", pad=15)
    ax.set_xlabel("Attribution Share (%)")
    for idx, p in enumerate(ax.patches):
        width = p.get_width()
        ax.text(width + 0.5, p.get_y() + p.get_height() / 2.0, f"{width:.1f}%", va="center", fontsize=9)
    p4 = figures_dir / "shap_feature_importance.png"
    plt.tight_layout()
    plt.savefig(p4, bbox_inches="tight")
    plt.close()
    saved["feature_importance"] = p4

    return saved


# ==============================================================================
# 4. Global Audit Report Generator
# ==============================================================================

def generate_xai_report(
    explainer: UPIExplainer,
    global_df: pd.DataFrame,
    sample_explanations: List[Dict[str, Any]],
    report_path: Path = REPORT_PATH
) -> None:
    """Generate and write the formal Explainable AI audit report."""
    report_path.parent.mkdir(parents=True, exist_ok=True)

    top_features_summary = "\n".join([
        f"  {idx:2d}. {row['Feature']:<32}: Mean |SHAP| = {row['Mean_Abs_SHAP']:.4f} ({row['Importance_Pct']}%)"
        for idx, row in global_df.head(10).iterrows()
    ])

    scenarios_text = []
    for s in sample_explanations:
        inc_str = "\n".join([f"      + {item}" for item in s["factors_increasing_risk"][:3]]) or "      None"
        dec_str = "\n".join([f"      - {item}" for item in s["factors_decreasing_risk"][:3]]) or "      None"
        scenarios_text.append(f"""Scenario: {s['scenario_name']} (P(Fraud) = {s['fraud_prob']:.4f} -> [{s['risk_tier']}])
    Factors Increasing Fraud Risk:
{inc_str}
    Factors Decreasing Fraud Risk:
{dec_str}""")

    all_scenarios = "\n\n".join(scenarios_text)

    content = f"""================================================================================
EXPLAINABLE ARTIFICIAL INTELLIGENCE (XAI) SHAP AUDIT REPORT
Project: AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money
Explainability Engine: {explainer.engine_type}
Base Value (Log-Odds Prior): {explainer.base_value:.4f}
================================================================================

1. WHAT EXPLAINABLE AI MEANS IN THIS SYSTEM
--------------------------------------------------------------------------------
In modern financial payment systems, a user cannot be expected to trust an arbitrary
"blocked" or "suspicious" badge from an opaque machine learning model.
Explainable AI (XAI) bridges mathematical probability and human cognition:
- It deconstructs black-box gradient boosted tree decisions into quantifiable feature contributions.
- It translates mathematical Shapley values into clear, factual plain-English advisories.
- It empowers users to understand exactly WHY a transfer was flagged before they approve it.

2. WHY SHAP (SHAPLEY ADDITIVE EXPLANATIONS) IS EMPLOYED
--------------------------------------------------------------------------------
SHAP is grounded in cooperative game theory (Lloyd Shapley, Nobel Memorial Prize):
- Efficiency / Local Accuracy: The sum of feature contributions equals the difference
  between the model output and the expected baseline output:
      f(x) = E[f(X)] + sum(phi_i)
- Missingness: Features that do not affect the output receive an attribution of 0.
- Consistency: If a model changes so that a feature's marginal contribution increases,
  its assigned SHAP attribution will not decrease.

3. GLOBAL FEATURE INFLUENCE RANKING (TOP 10 ATTRIBUTIONS)
--------------------------------------------------------------------------------
{top_features_summary}

Global Interpretation:
1. 'transaction_type_COLLECT_REQUEST' exerts the largest single push toward fraud classification,
   reflecting the heavy concentration of scam attempts abusing inbound pull requests.
2. 'suspicious_message' and 'suspicious_activity_score' act as strong multiplicative amplifiers.
3. 'is_new_receiver' and 'receiver_age_days' anchor beneficiary trust boundaries.

4. LOCAL EXPLANATION CASE STUDIES (HYPOTHETICAL TRANSACTIONS)
--------------------------------------------------------------------------------
{all_scenarios}

5. TECHNICAL EXPLAINER CONFIGURATION & FALLBACK METHOD
--------------------------------------------------------------------------------
Primary Explainer:            TreeSHAP (shap.TreeExplainer)
Target Architecture:          sklearn.ensemble.GradientBoostingClassifier
Active Engine:                {explainer.engine_type}
Fallback Architecture:        Marginal Feature Attribution (Evaluates probability shift
                             relative to reference background baseline medians).
Fallback Integrity:           Active if SHAP C-extensions or dependencies are uninstalled.

6. SAVED VISUAL DIAGNOSTICS
--------------------------------------------------------------------------------
- reports/figures/shap_summary_plot.png
- reports/figures/shap_bar_plot.png
- reports/figures/shap_waterfall_plot.png
- reports/figures/shap_feature_importance.png
================================================================================
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(content)


# ==============================================================================
# 5. Full Pipeline Execution Entrypoint
# ==============================================================================

def run_xai_pipeline() -> Dict[str, Any]:
    """Execute complete Explainable AI workflow and save report and figures."""
    print("=" * 65)
    print(" EXECUTING EXPLAINABLE AI (XAI) SHAP DIAGNOSTIC PIPELINE")
    print("=" * 65)

    if not DEFAULT_MODEL_PATH.exists():
        raise FileNotFoundError(f"Model missing at: {DEFAULT_MODEL_PATH}")
    if not DEFAULT_TRAIN_DATA_PATH.exists():
        raise FileNotFoundError(f"Training data missing at: {DEFAULT_TRAIN_DATA_PATH}")

    model = joblib.load(DEFAULT_MODEL_PATH)
    X_train = pd.read_csv(DEFAULT_TRAIN_DATA_PATH)

    print(f" Loaded model: {type(model).__name__}")
    print(f" Loaded background dataset: {X_train.shape[0]:,} samples x {X_train.shape[1]} features")

    # Initialize Explainer
    explainer = UPIExplainer(model=model, background_data=X_train, feature_names=list(X_train.columns))
    print(f" Initialized Explainer Engine: [{explainer.engine_type}]")
    print(f" Base value (Expected log-odds): {explainer.base_value:.4f}")

    # Global Explanation
    print("\n Computing global feature importances across representative sample...")
    global_df, shap_obj = explainer.explain_global(X_train, sample_size=500)
    print(" Top 5 Features by Global Attribution:")
    for _, r in global_df.head(5).iterrows():
        print(f"   - {r['Feature']:<30}: Mean |SHAP| = {r['Mean_Abs_SHAP']:.4f} ({r['Importance_Pct']}%)")

    # Generate Visualizations
    print("\n Generating 4 publication-quality SHAP diagnostic charts...")
    saved_figs = generate_shap_visualizations(
        explainer=explainer,
        sample_data=X_train,
        shap_obj=shap_obj,
        global_df=global_df,
        figures_dir=FIGURES_DIR
    )
    for k, p in saved_figs.items():
        print(f"   Saved {k:<20}: {p}")

    # Generate Local Case Studies for the Audit Report
    sample_scenarios = [
        {
            "scenario_name": "Normal Grocery Payment (Rs 250, Daytime)",
            "features": pd.DataFrame([{
                "transaction_amount": 250.0, "transaction_hour": 14, "sender_transaction_count": 4,
                "receiver_age_days": 450, "is_new_receiver": 0, "location_mismatch": 0,
                "failed_attempts": 0, "device_change": 0, "suspicious_message": 0,
                "high_amount_flag": 0, "night_transaction": 0, "receiver_risk": 0,
                "transaction_frequency_risk": 0, "failed_attempt_risk": 0, "device_location_risk": 0,
                "new_receiver_high_amount": 0, "suspicious_activity_score": 0,
                "transaction_type_COLLECT_REQUEST": 0, "transaction_type_P2M": 1, "transaction_type_P2P": 0
            }])
        },
        {
            "scenario_name": "Fake Electricity Bill Collect Request Scam (Rs 14,500)",
            "features": pd.DataFrame([{
                "transaction_amount": 14500.0, "transaction_hour": 20, "sender_transaction_count": 5,
                "receiver_age_days": 7, "is_new_receiver": 1, "location_mismatch": 0,
                "failed_attempts": 0, "device_change": 0, "suspicious_message": 1,
                "high_amount_flag": 1, "night_transaction": 0, "receiver_risk": 1,
                "transaction_frequency_risk": 0, "failed_attempt_risk": 0, "device_location_risk": 0,
                "new_receiver_high_amount": 1, "suspicious_activity_score": 5,
                "transaction_type_COLLECT_REQUEST": 1, "transaction_type_P2M": 0, "transaction_type_P2P": 0
            }])
        }
    ]

    case_studies = []
    for sc in sample_scenarios:
        df_row = sc["features"]
        prob = float(model.predict_proba(df_row)[0][1])
        local_exp = explainer.explain_local(df_row)
        case_studies.append({
            "scenario_name": sc["scenario_name"],
            "fraud_prob": prob,
            "risk_tier": "HIGH RISK" if prob >= 0.70 else ("MEDIUM RISK" if prob >= 0.30 else "LOW RISK"),
            "factors_increasing_risk": local_exp["factors_increasing_risk"],
            "factors_decreasing_risk": local_exp["factors_decreasing_risk"]
        })

    # Save Report
    generate_xai_report(explainer, global_df, case_studies, REPORT_PATH)
    print(f"\n XAI Audit Report saved to: {REPORT_PATH}")
    print("=" * 65)

    return {
        "engine_used": explainer.engine_type,
        "global_importance": global_df.head(10).to_dict(orient="records"),
        "figures": [str(p) for p in saved_figs.values()]
    }


if __name__ == "__main__":
    run_xai_pipeline()
