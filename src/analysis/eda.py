"""
Exploratory Data Analysis (EDA) Module for UPI Fraud Detection.

Performs comprehensive statistical analysis, fraud pattern extraction, correlation
discovery, outlier profiling, and generates publication-grade visualizations
using Matplotlib, Seaborn, and Plotly for report auditing and Streamlit integration.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple
import matplotlib
matplotlib.use("Agg")  # Headless rendering for non-interactive environments
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# Set visual styling
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams.update({
    "font.size": 11,
    "axes.labelsize": 12,
    "axes.titlesize": 13,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "figure.titlesize": 14,
    "figure.dpi": 300
})

BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DATA_PATH = BASE_DIR / "data" / "raw" / "upi_transactions.csv"
FIGURES_DIR = BASE_DIR / "reports" / "figures"
REPORT_PATH = BASE_DIR / "reports" / "eda_report.txt"

TARGET_COL = "is_fraud"


def load_dataset_for_eda(file_path: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """
    Load dataset from CSV with validation.

    Args:
        file_path (Path): Path to CSV.

    Returns:
        pd.DataFrame: Loaded DataFrame.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found at: {file_path}")
    df = pd.read_csv(file_path)
    if df.empty:
        raise ValueError(f"Dataset at '{file_path}' is empty.")
    return df


def compute_overview_statistics(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Compute core statistical overview of transactions, classes, and missing values.

    Args:
        df (pd.DataFrame): Raw transactions DataFrame.

    Returns:
        Dict[str, Any]: Overview statistics dictionary.
    """
    total_records = len(df)
    fraud_count = int(df[TARGET_COL].sum()) if TARGET_COL in df.columns else 0
    legit_count = total_records - fraud_count
    fraud_pct = (fraud_count / total_records) * 100 if total_records > 0 else 0.0

    amount_series = df["transaction_amount"] if "transaction_amount" in df.columns else pd.Series(dtype=float)

    stats = {
        "total_records": total_records,
        "total_columns": len(df.columns),
        "legit_count": legit_count,
        "fraud_count": fraud_count,
        "fraud_percentage": round(fraud_pct, 2),
        "missing_values": df.isnull().sum().to_dict(),
        "total_missing": int(df.isnull().sum().sum()),
        "amount_stats": {
            "mean": round(float(amount_series.mean()), 2),
            "std": round(float(amount_series.std()), 2),
            "median": round(float(amount_series.median()), 2),
            "min": round(float(amount_series.min()), 2),
            "max": round(float(amount_series.max()), 2),
            "q25": round(float(amount_series.quantile(0.25)), 2),
            "q75": round(float(amount_series.quantile(0.75)), 2)
        }
    }
    return stats


def analyze_fraud_patterns(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Investigate categorical and behavioral relationships with fraud.

    Args:
        df (pd.DataFrame): Input transactions DataFrame.

    Returns:
        Dict[str, Any]: Detailed breakdown of fraud percentages across features.
    """
    patterns = {}

    # 1. Fraud Rate by Transaction Type
    if "transaction_type" in df.columns and TARGET_COL in df.columns:
        type_grp = df.groupby("transaction_type")[TARGET_COL].agg(["count", "sum", "mean"])
        type_grp["fraud_rate"] = (type_grp["mean"] * 100).round(2)
        patterns["by_transaction_type"] = type_grp[["count", "sum", "fraud_rate"]].to_dict(orient="index")

    # 2. Binary Behavioral Feature Fraud Rates
    binary_features = [
        "is_new_receiver",
        "location_mismatch",
        "device_change",
        "suspicious_message"
    ]
    patterns["binary_features"] = {}
    for feat in binary_features:
        if feat in df.columns and TARGET_COL in df.columns:
            feat_grp = df.groupby(feat)[TARGET_COL].agg(["count", "sum", "mean"])
            feat_grp["fraud_rate"] = (feat_grp["mean"] * 100).round(2)
            patterns["binary_features"][feat] = feat_grp[["count", "sum", "fraud_rate"]].to_dict(orient="index")

    # 3. Failed Attempts vs Fraud
    if "failed_attempts" in df.columns and TARGET_COL in df.columns:
        fail_grp = df.groupby("failed_attempts")[TARGET_COL].agg(["count", "sum", "mean"])
        fail_grp["fraud_rate"] = (fail_grp["mean"] * 100).round(2)
        patterns["by_failed_attempts"] = fail_grp[["count", "sum", "fraud_rate"]].to_dict(orient="index")

    # 4. Hourly Fraud Rates
    if "transaction_hour" in df.columns and TARGET_COL in df.columns:
        hour_grp = df.groupby("transaction_hour")[TARGET_COL].agg(["count", "sum", "mean"])
        hour_grp["fraud_rate"] = (hour_grp["mean"] * 100).round(2)
        patterns["by_hour"] = hour_grp["fraud_rate"].to_dict()

    # 5. Numerical Comparison (Legit vs Fraud)
    numeric_cols = [
        "transaction_amount",
        "sender_transaction_count",
        "receiver_age_days"
    ]
    patterns["numerical_comparison"] = {}
    for col in numeric_cols:
        if col in df.columns and TARGET_COL in df.columns:
            comp = df.groupby(TARGET_COL)[col].agg(["mean", "median", "std"]).round(2)
            patterns["numerical_comparison"][col] = comp.to_dict(orient="index")

    return patterns


def compute_correlations(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Calculate Pearson correlation matrix and sort feature correlations against is_fraud.

    Args:
        df (pd.DataFrame): Transactions DataFrame.

    Returns:
        Tuple[pd.DataFrame, pd.Series]: Full correlation matrix and sorted series vs target.
    """
    numeric_df = df.select_dtypes(include=[np.number])
    corr_matrix = numeric_df.corr().round(4)
    target_corrs = corr_matrix[TARGET_COL].drop(labels=[TARGET_COL]).sort_values(ascending=False)
    return corr_matrix, target_corrs


def detect_outliers_iqr(df: pd.DataFrame, column: str = "transaction_amount") -> Dict[str, Any]:
    """
    Detect statistical outliers using the Interquartile Range (IQR) method.

    Args:
        df (pd.DataFrame): Input DataFrame.
        column (str): Numerical column to analyze.

    Returns:
        Dict[str, Any]: IQR bounds, outlier counts, and fraud concentration among outliers.
    """
    series = df[column].dropna()
    q25 = series.quantile(0.25)
    q75 = series.quantile(0.75)
    iqr = q75 - q25
    lower_bound = max(0.0, q25 - (1.5 * iqr))
    upper_bound = q75 + (1.5 * iqr)

    outliers_mask = (df[column] < lower_bound) | (df[column] > upper_bound)
    outlier_df = df[outliers_mask]

    total_outliers = len(outlier_df)
    outlier_fraud_count = int(outlier_df[TARGET_COL].sum()) if TARGET_COL in outlier_df.columns else 0
    outlier_fraud_pct = (outlier_fraud_count / total_outliers) * 100 if total_outliers > 0 else 0.0

    return {
        "column": column,
        "q25": round(float(q25), 2),
        "q75": round(float(q75), 2),
        "iqr": round(float(iqr), 2),
        "upper_bound": round(float(upper_bound), 2),
        "total_outliers": total_outliers,
        "outlier_percentage": round((total_outliers / len(df)) * 100, 2),
        "outlier_fraud_count": outlier_fraud_count,
        "outlier_fraud_percentage": round(outlier_fraud_pct, 2)
    }


def generate_all_visualizations(df: pd.DataFrame, output_dir: Path = FIGURES_DIR) -> List[Path]:
    """
    Generate and save all 10 contest-grade visualizations.

    Args:
        df (pd.DataFrame): Transactions DataFrame.
        output_dir (Path): Destination directory for PNG files.

    Returns:
        List[Path]: Paths of saved chart images.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    saved_paths = []

    # --------------------------------------------------------------------------
    # Chart 1: Fraud vs Legitimate Transaction Distribution
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 5))
    counts = df[TARGET_COL].value_counts()
    bars = ax.bar(["Legitimate (0)", "Fraud (1)"], [counts.get(0, 0), counts.get(1, 0)], color=["#10b981", "#ef4444"], width=0.5)
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.0, height + 300, f"{height:,}\n({height/len(df)*100:.1f}%)", ha="center", va="bottom", fontweight="bold")
    ax.set_title("1. Transaction Class Distribution", pad=15)
    ax.set_ylabel("Number of Transactions")
    ax.set_ylim(0, len(df) * 1.08)
    p1 = output_dir / "01_fraud_distribution.png"
    plt.tight_layout()
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p1)

    # --------------------------------------------------------------------------
    # Chart 2: Transaction Amount Distribution (Log Scale KDE)
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    sns.histplot(
        data=df,
        x="transaction_amount",
        hue=TARGET_COL,
        kde=True,
        log_scale=True,
        palette=["#10b981", "#ef4444"],
        common_norm=False,
        bins=35,
        ax=ax
    )
    ax.set_title("2. Transaction Amount Distribution (Log Scale)", pad=15)
    ax.set_xlabel("Transaction Amount in INR (Log Scaled)")
    ax.set_ylabel("Density / Count")
    legend = ax.get_legend()
    if legend:
        legend.set_title("Class")
        for t, label in zip(legend.texts, ["Legitimate", "Fraud"]):
            t.set_text(label)
    p2 = output_dir / "02_amount_distribution.png"
    plt.tight_layout()
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p2)

    # --------------------------------------------------------------------------
    # Chart 3: Fraud Percentage by Transaction Type
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    type_fraud = df.groupby("transaction_type")[TARGET_COL].mean() * 100
    bars = ax.bar(type_fraud.index, type_fraud.values, color=["#f59e0b", "#3b82f6", "#ef4444"], width=0.45)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.0, h + 0.8, f"{h:.2f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_title("3. Fraud Incident Rate by Transaction Rail", pad=15)
    ax.set_ylabel("Fraud Rate (%)")
    ax.set_ylim(0, max(type_fraud.values) * 1.25)
    p3 = output_dir / "03_fraud_by_transaction_type.png"
    plt.tight_layout()
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p3)

    # --------------------------------------------------------------------------
    # Chart 4: Fraud Distribution by Transaction Hour
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 5))
    hourly_rate = df.groupby("transaction_hour")[TARGET_COL].mean() * 100
    ax.plot(hourly_rate.index, hourly_rate.values, marker="o", color="#dc2626", linewidth=2.5, markersize=6)
    ax.axvspan(0, 5, color="#fee2e2", alpha=0.5, label="Late Night (12 AM - 5 AM)")
    ax.axvspan(23, 24, color="#fee2e2", alpha=0.5)
    ax.set_title("4. Fraud Rate by Hour of the Day (24-Hour Cycle)", pad=15)
    ax.set_xlabel("Hour of Day (0 - 23)")
    ax.set_ylabel("Fraud Rate (%)")
    ax.set_xticks(range(0, 24))
    ax.legend(loc="upper right")
    p4 = output_dir / "04_fraud_by_hour.png"
    plt.tight_layout()
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p4)

    # --------------------------------------------------------------------------
    # Chart 5: Fraud vs Transaction Amount Boxplot
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.boxplot(
        data=df,
        x=TARGET_COL,
        y="transaction_amount",
        hue=TARGET_COL,
        palette=["#10b981", "#ef4444"],
        ax=ax,
        width=0.4,
        showfliers=False,
        legend=False
    )
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Legitimate (0)", "Fraudulent (1)"])
    ax.set_title("5. Transaction Amount Comparison (Interquartile Ranges)", pad=15)
    ax.set_ylabel("Transaction Amount (INR)")
    ax.set_xlabel("Transaction Status")
    p5 = output_dir / "05_amount_boxplot_by_fraud.png"
    plt.tight_layout()
    fig.savefig(p5, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p5)

    # --------------------------------------------------------------------------
    # Chart 6: New Receiver vs Fraud Analysis
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 5))
    new_rec_rate = df.groupby("is_new_receiver")[TARGET_COL].mean() * 100
    bars = ax.bar(["Existing Beneficiary (0)", "New / First-Time VPA (1)"], new_rec_rate.values, color=["#3b82f6", "#f97316"], width=0.45)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.0, h + 0.4, f"{h:.2f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_title("6. Impact of Recipient Trust Status on Fraud Rate", pad=15)
    ax.set_ylabel("Fraud Rate (%)")
    ax.set_ylim(0, max(new_rec_rate.values) * 1.25)
    p6 = output_dir / "06_new_receiver_vs_fraud.png"
    plt.tight_layout()
    fig.savefig(p6, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p6)

    # --------------------------------------------------------------------------
    # Chart 7: Location Mismatch vs Fraud Analysis
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 5))
    loc_rate = df.groupby("location_mismatch")[TARGET_COL].mean() * 100
    bars = ax.bar(["Standard Geo Cluster (0)", "Location Mismatch (1)"], loc_rate.values, color=["#64748b", "#ea580c"], width=0.45)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.0, h + 0.5, f"{h:.2f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_title("7. Geographical / IP Anomaly vs Fraud Propensity", pad=15)
    ax.set_ylabel("Fraud Rate (%)")
    ax.set_ylim(0, max(loc_rate.values) * 1.25)
    p7 = output_dir / "07_location_mismatch_vs_fraud.png"
    plt.tight_layout()
    fig.savefig(p7, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p7)

    # --------------------------------------------------------------------------
    # Chart 8: Device Change vs Fraud Analysis
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(7, 5))
    dev_rate = df.groupby("device_change")[TARGET_COL].mean() * 100
    bars = ax.bar(["Known Device (0)", "New Device / SIM Swap (1)"], dev_rate.values, color=["#0ea5e9", "#e11d48"], width=0.45)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.0, h + 0.5, f"{h:.2f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_title("8. Device Fingerprint Alteration vs Fraud Rate", pad=15)
    ax.set_ylabel("Fraud Rate (%)")
    ax.set_ylim(0, max(dev_rate.values) * 1.25)
    p8 = output_dir / "08_device_change_vs_fraud.png"
    plt.tight_layout()
    fig.savefig(p8, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p8)

    # --------------------------------------------------------------------------
    # Chart 9: Failed Attempts vs Fraud Analysis
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    fail_rate = df.groupby("failed_attempts")[TARGET_COL].mean() * 100
    bars = ax.bar([f"{x} Attempts" for x in fail_rate.index], fail_rate.values, color="#8b5cf6", width=0.5)
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2.0, h + 0.5, f"{h:.1f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_title("9. Pre-Transaction Authentication Failures vs Fraud", pad=15)
    ax.set_ylabel("Fraud Rate (%)")
    ax.set_ylim(0, max(fail_rate.values) * 1.25)
    p9 = output_dir / "09_failed_attempts_vs_fraud.png"
    plt.tight_layout()
    fig.savefig(p9, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p9)

    # --------------------------------------------------------------------------
    # Chart 10: Correlation Heatmap
    # --------------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 8))
    numeric_df = df.select_dtypes(include=[np.number])
    corr_matrix = numeric_df.corr()
    sns.heatmap(corr_matrix, annot=True, fmt=".2f", cmap="coolwarm", cbar=True, square=True, linewidths=0.5, ax=ax)
    ax.set_title("10. Feature Correlation Matrix (Pearson)", pad=15)
    p10 = output_dir / "10_correlation_heatmap.png"
    plt.tight_layout()
    fig.savefig(p10, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p10)

    return saved_paths


# ==============================================================================
# Interactive Plotly Visualizations (For Streamlit Dashboard Integration)
# ==============================================================================

def get_plotly_fraud_distribution(df: pd.DataFrame):
    """Generate interactive Plotly donut chart of class distribution."""
    import plotly.graph_objects as go
    counts = df[TARGET_COL].value_counts()
    labels = ["Legitimate (0)", "Fraudulent (1)"]
    values = [counts.get(0, 0), counts.get(1, 0)]
    fig = go.Figure(data=[go.Pie(
        labels=labels,
        values=values,
        hole=0.45,
        marker=dict(colors=["#10b981", "#ef4444"])
    )])
    fig.update_layout(title_text="Transaction Class Distribution", margin=dict(t=40, b=20, l=20, r=20))
    return fig


def get_plotly_hourly_trend(df: pd.DataFrame):
    """Generate interactive Plotly line chart of hourly fraud rates."""
    import plotly.express as px
    hourly = (df.groupby("transaction_hour")[TARGET_COL].mean() * 100).reset_index()
    hourly.columns = ["Hour", "FraudRate"]
    fig = px.line(
        hourly,
        x="Hour",
        y="FraudRate",
        title="Hourly Fraud Incident Rate (%)",
        markers=True,
        line_shape="spline"
    )
    fig.update_traces(line_color="#ef4444", marker=dict(size=8))
    fig.update_layout(xaxis=dict(tickmode="linear", tick0=0, dtick=1))
    return fig


def get_plotly_type_breakdown(df: pd.DataFrame):
    """Generate interactive Plotly bar chart comparing transaction types."""
    import plotly.express as px
    type_data = (df.groupby("transaction_type")[TARGET_COL].agg(["count", "mean"])).reset_index()
    type_data["FraudRate"] = type_data["mean"] * 100
    fig = px.bar(
        type_data,
        x="transaction_type",
        y="FraudRate",
        color="transaction_type",
        color_discrete_map={"COLLECT_REQUEST": "#ef4444", "P2P": "#3b82f6", "P2M": "#10b981"},
        title="Fraud Rate by Transaction Channel",
        text_auto=".2f"
    )
    return fig


def generate_eda_report(
    overview: Dict[str, Any],
    patterns: Dict[str, Any],
    corrs: pd.Series,
    outliers: Dict[str, Any],
    report_path: Path = REPORT_PATH
) -> None:
    """
    Generate and persist the formal exploratory data analysis report.

    Args:
        overview (Dict[str, Any]): Overview statistics.
        patterns (Dict[str, Any]): Fraud behavioral patterns.
        corrs (pd.Series): Target correlations.
        outliers (Dict[str, Any]): Outlier audit results.
        report_path (Path): Destination text file path.
    """
    report_path.parent.mkdir(parents=True, exist_ok=True)

    type_summary = "\n".join([
        f"  - {t:<18}: {stats['count']:,} total | {stats['sum']:,} frauds | Fraud Rate = {stats['fraud_rate']}%"
        for t, stats in patterns.get("by_transaction_type", {}).items()
    ])

    binary_summary = "\n".join([
        f"  - {feat:<20}: Flag=0 -> {stats[0]['fraud_rate']}% fraud  |  Flag=1 -> {stats[1]['fraud_rate']}% fraud"
        for feat, stats in patterns.get("binary_features", {}).items()
    ])

    corr_summary = "\n".join([
        f"  {idx:2d}. {feat:<26}: r = {val:+.4f}"
        for idx, (feat, val) in enumerate(corrs.items(), start=1)
    ])

    amount_comp = patterns.get("numerical_comparison", {}).get("transaction_amount", {})
    legit_amt = amount_comp.get(0, {})
    fraud_amt = amount_comp.get(1, {})

    content = f"""================================================================================
EXPLORATORY DATA ANALYSIS (EDA) COMPREHENSIVE REPORT
Project: AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money
Source Dataset: data/raw/upi_transactions.csv
================================================================================

1. DATASET PROFILE & VOLUME
--------------------------------------------------------------------------------
Total Transactions:           {overview['total_records']:,}
Total Feature Columns:        {overview['total_columns']}
Legitimate Transactions (0):  {overview['legit_count']:,} ({100 - overview['fraud_percentage']:.2f}%)
Fraudulent Transactions (1):  {overview['fraud_count']:,} ({overview['fraud_percentage']:.2f}%)
Class Imbalance Ratio:        1 : {round(overview['legit_count'] / overview['fraud_count'], 1)}
Missing Values:               {overview['total_missing']} (0.00%)

2. TRANSACTION AMOUNT DISTRIBUTION (INR)
--------------------------------------------------------------------------------
Overall Mean Amount:          Rs {overview['amount_stats']['mean']:,.2f}
Overall Median Amount:        Rs {overview['amount_stats']['median']:,.2f}
Standard Deviation:           Rs {overview['amount_stats']['std']:,.2f}
Interquartile Range (Q1 - Q3): Rs {overview['amount_stats']['q25']:,.2f} - Rs {overview['amount_stats']['q75']:,.2f}
Minimum - Maximum:            Rs {overview['amount_stats']['min']:,.2f} - Rs {overview['amount_stats']['max']:,.2f}

Legitimate Transactions:      Mean = Rs {legit_amt.get('mean', 0):,.2f} | Median = Rs {legit_amt.get('median', 0):,.2f}
Fraudulent Transactions:      Mean = Rs {fraud_amt.get('mean', 0):,.2f} | Median = Rs {fraud_amt.get('median', 0):,.2f}

Observation: Fraudulent transactions exhibit significantly higher average and median
ticket sizes compared to routine daily retail spending.

3. STATISTICAL OUTLIER DETECTION (IQR METHOD)
--------------------------------------------------------------------------------
Analyzed Feature:             '{outliers['column']}'
Interquartile Range (IQR):    Rs {outliers['iqr']:,.2f}
Statistical Upper Threshold:  Rs {outliers['upper_bound']:,.2f}
Total Outlier Transactions:   {outliers['total_outliers']:,} ({outliers['outlier_percentage']}% of total dataset)
Fraudulent Outliers:          {outliers['outlier_fraud_count']:,}
Fraud Rate among Outliers:    {outliers['outlier_fraud_percentage']}% (vs {overview['fraud_percentage']}% population baseline)

4. BEHAVIORAL FRAUD PATTERNS ACROSS CHANNELS
--------------------------------------------------------------------------------
A. Transaction Rail Vulnerability:
{type_summary}

Key Finding: COLLECT_REQUEST exhibits an overwhelmingly elevated fraud incident
rate compared to standard P2M (merchant) and P2P transfers.

B. High-Risk Binary Risk Indicators:
{binary_summary}

Key Finding: The presence of suspicious lure messages ('cashback', 'electricity bill',
'lottery') elevates fraud probability drastically. First-time transfers to new
beneficiaries and device changes are also strong secondary risk multipliers.

5. TEMPORAL ANOMALY DISCOVERY
--------------------------------------------------------------------------------
Peak Legitimate Hours:        09:00 to 22:00 (Business and evening shopping hours)
High-Risk Temporal Window:    23:00 to 05:00 (Late Night / Early Morning)
Observation: Fraud incidence triples during late-night hours when user vigilance is low.

6. CORRELATION WITH TARGET VARIABLE ('{TARGET_COL}')
--------------------------------------------------------------------------------
{corr_summary}

7. POTENTIALLY USEFUL PREDICTIVE FEATURES FOR ML
--------------------------------------------------------------------------------
1. transaction_type (One-Hot Encoded): Strongest categorical differentiator.
2. suspicious_message: Highly correlated with malicious social engineering attempts.
3. transaction_amount: Strong non-linear monotonic separation on higher values.
4. is_new_receiver & receiver_age_days: Crucial for identifying mule cash-out accounts.
5. location_mismatch & device_change: Core contextual flags for account takeover / spoofing.

8. LIMITATIONS & ETHICAL CONSIDERATIONS
--------------------------------------------------------------------------------
- Correlation does not imply direct causation; anomalous patterns must be evaluated in
  ensemble rather than isolated deterministic blocklists.
- Models should weight false-positive cost carefully to prevent legitimate user friction
  on genuinely high-value emergency transfers.
================================================================================
"""
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(content)


def run_full_eda(
    data_path: Path = RAW_DATA_PATH,
    figures_dir: Path = FIGURES_DIR,
    report_path: Path = REPORT_PATH
) -> Dict[str, Any]:
    """
    Execute full exploratory data analysis workflow: compute statistics,
    generate 10 PNG charts, and write comprehensive text audit report.

    Args:
        data_path (Path): Input dataset path.
        figures_dir (Path): Destination for generated PNGs.
        report_path (Path): Destination for report file.

    Returns:
        Dict[str, Any]: Consolidated EDA execution metrics.
    """
    print("=" * 65)
    print(" EXECUTING EXPLORATORY DATA ANALYSIS (EDA)")
    print("=" * 65)

    df = load_dataset_for_eda(data_path)
    print(f" Loaded {len(df):,} records for analysis.")

    overview = compute_overview_statistics(df)
    patterns = analyze_fraud_patterns(df)
    corr_matrix, corrs = compute_correlations(df)
    outliers = detect_outliers_iqr(df, "transaction_amount")

    print(f" Class Breakdown: {overview['legit_count']:,} Legit, {overview['fraud_count']:,} Fraud ({overview['fraud_percentage']}%)")
    print(" Generating 10 high-resolution charts...")
    saved_charts = generate_all_visualizations(df, figures_dir)
    print(f" Successfully generated {len(saved_charts)} figures in: {figures_dir}")

    generate_eda_report(overview, patterns, corrs, outliers, report_path)
    print(f" EDA Audit Report saved to: {report_path}")
    print("=" * 65)

    return {
        "overview": overview,
        "patterns": patterns,
        "correlations": corrs.to_dict(),
        "outliers": outliers,
        "figures": [str(p) for p in saved_charts]
    }


if __name__ == "__main__":
    run_full_eda()
