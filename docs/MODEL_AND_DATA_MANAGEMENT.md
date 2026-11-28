# Model & Dataset Management: AI-Powered UPI Fraud Detection

This document specifies the data governance, file size footprints, synthetic provenance, Git LFS usage guidelines, and end-to-end retraining reproducibility for the **AI-Powered UPI Fraud Detection System**.

---

## 1. File Size Audit & Storage Footprint

A complete audit of all datasets, models, artifacts, and figures in the repository:

### A. Raw Synthetic Datasets (`data/raw/`)
| File | Size | Purpose | Tracked in Git |
| :--- | :---: | :--- | :---: |
| `upi_transactions.csv` | **1.25 MB** | 25,000 synthetic transaction telemetry records calibrated to NPCI advisories | **Yes** (Essential baseline) |
| `upi_scam_messages.csv` | **789 KB** | 6,000 synthetic scam and legitimate SMS/payment notes across 9 tactics | **Yes** (Essential baseline) |

### B. Machine Learning Models & Transformers (`artifacts/`)
| File | Size | Purpose | Tracked in Git |
| :--- | :---: | :--- | :---: |
| `artifacts/models/best_model.joblib` | **373 KB** | Champion Gradient Boosting model ($P_{\text{behavioral}}$) | **Yes** (Immediate execution) |
| `artifacts/models/message_model.joblib` | **97 KB** | Champion TF-IDF + Multinomial Naive Bayes model ($P_{\text{nlp}}$) | **Yes** (Immediate execution) |
| `artifacts/models/model_metadata.json` | **7 KB** | Hyperparameters, metric summaries, and calibrated cutoff threshold ($\tau = 0.30$) | **Yes** |
| `artifacts/feature_engineering.joblib` | **822 B** | Fitted percentile thresholds and ratio transformers | **Yes** |
| `artifacts/preprocessor.joblib` | **4.0 KB** | Fitted ColumnTransformer (RobustScaler, OneHotEncoder) | **Yes** |
| `artifacts/models/random_forest.joblib` | **3.38 MB** | Baseline Random Forest comparison model | **Yes** |
| `artifacts/models/gradient_boosting.joblib` | **373 KB** | Standalone Gradient Boosting serial | **Yes** |
| `artifacts/models/decision_tree.joblib` | **14 KB** | Baseline Decision Tree comparison model | **Yes** |
| `artifacts/models/logistic_regression.joblib` | **2.6 KB** | Baseline Logistic Regression comparison model | **Yes** |

### C. Processed Feature Splits (`data/processed/`)
| File | Size | Generation Pipeline | Tracked in Git |
| :--- | :---: | :--- | :---: |
| `X_train.csv` | **3.84 MB** | `src/data/preprocess.py` | Excluded via `.gitignore` (Reproducible) |
| `X_test.csv` | **962 KB** | `src/data/preprocess.py` | Excluded via `.gitignore` (Reproducible) |
| `X_train_engineered.csv` | **978 KB** | `src/features/feature_engineering.py` | Excluded via `.gitignore` (Reproducible) |
| `X_test_engineered.csv` | **244 KB** | `src/features/feature_engineering.py` | Excluded via `.gitignore` (Reproducible) |
| `y_train.csv` | **60 KB** | `src/data/preprocess.py` | Excluded via `.gitignore` (Reproducible) |
| `y_test.csv` | **15 KB** | `src/data/preprocess.py` | Excluded via `.gitignore` (Reproducible) |

### D. Diagnostic Plots & Figures (`reports/figures/`)
- 20 high-resolution PNG plots (ROC curves, PR curves, TreeSHAP waterfalls, correlation heatmaps) totaling **~3.2 MB**. All individual images are under **430 KB**.

---

## 2. Git Large File Storage (Git LFS) Guidelines

### Current Repository Status
- **GitHub Hard Limit**: 100 MB per file.
- **GitHub Soft Warning Limit**: 50 MB per file.
- **Maximum File Size in Project**: `X_train.csv` (3.84 MB) and `random_forest.joblib` (3.38 MB).
- **Result**: All tracked files are well below limits. Standard Git tracking operates efficiently without forcing Git LFS overhead on contributors.

### Enterprise / Large Dataset Scaling with Git LFS
If you extend this project with larger raw payment logs (>50 MB) or deep learning transformer checkpoints (e.g. BERT/RoBERTa weights >200 MB), enable Git LFS:

```powershell
# 1. Install Git LFS on your system
git lfs install

# 2. Track binary model weights and large datasets
git lfs track "*.joblib"
git lfs track "data/raw/*.csv"

# 3. Add .gitattributes to tracking
git add .gitattributes
git commit -m "chore: enable Git LFS tracking for models and datasets"
```

---

## 3. Synthetic Dataset Provenance & Privacy

1. **Zero Real Customer Data**: All records are generated programmatically using domain parameters derived from public NPCI whitepapers, CERT-In threat advisories, and RBI fraud reports.
2. **Deterministic Seeds**: Datasets are seeded (`random_state=42`) ensuring bit-for-bit reproducibility.
3. **No PII**: All recipient names, VPAs (e.g., `user123@okhdfcbank`), and mobile numbers are completely fictional.

---

## 4. End-to-End Retraining Reproducibility

To re-generate all datasets, process features, and retrain every model from scratch, execute:

```powershell
# Step 1: Synthesize raw datasets (25k transactions, 6k messages)
python -m src.data.generate_dataset
python -m src.data.generate_messages

# Step 2: Preprocess tabular data and create train/test splits
python -m src.data.preprocess

# Step 3: Run feature engineering and save fitted transformer
python -m src.features.feature_engineering

# Step 4: Train all tabular ML models (Gradient Boosting, Random Forest, etc.)
python -m src.models.train

# Step 5: Train and calibrate the NLP scam classifier
python -m src.models.train_message_model

# Step 6: Evaluate holdout performance and generate metric reports
python -m src.models.evaluate

# Step 7: Verify runtime health
python healthcheck.py --preflight
```
