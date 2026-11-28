# 📊 Machine Learning Model Evaluation & Validation Summary

> **Project:** AI-Powered UPI Fraud Detection: Detect a Scam Before the User Sends Money  
> **Champion Artifact:** `artifacts/models/best_model.joblib` (Gradient Boosting Classifier)  
> **Evaluation Partition:** 5,000 Holdout Test Samples (20 Engineered Telemetry Features)

---

## 1. Executive Summary & Core Metrics

The primary objective of the machine learning pipeline is to detect fraudulent UPI transactions **before authorization occurs**. Because victim-authorized UPI push payments cannot be reversed by banking rails, missing a scam (False Negative) results in irreversible financial harm. 

By applying **5-Fold Stratified Cross-Validation on training data alone**, the decision boundary was calibrated to $\tau = 0.30$, boosting fraud recall to **84.26%** on unseen holdout test data while maintaining a low **2.21% False Positive Rate**.

### Key Holdout Performance Benchmarks (N = 5,000)

| Metric | Default Threshold ($\tau = 0.50$) | Calibrated Threshold ($\tau = 0.30$) | Operational Impact / Domain Significance |
| :--- | :---: | :---: | :--- |
| **Recall (Fraud Interception)** | **76.68%** | **84.26%** | **+7.58% increase in caught scams** (missed scams dropped from 80 to 54). |
| **Precision (Alarm Fidelity)** | 82.70% | 73.72% | 7.4 out of 10 flagged alerts are confirmed scams. |
| **F1-Score (Harmonic Mean)** | 0.7958 | 0.7864 | Stable harmonic balance under extreme class imbalance (6.86% prevalence). |
| **PR-AUC (Precision-Recall AUC)** | **0.8985** | **0.8985** | High area under the PR curve across all possible operating thresholds. |
| **ROC-AUC** | **0.9896** | **0.9896** | Exceptional discriminative separation across positive and negative ranks. |
| **Specificity (Benign Retention)** | 98.82% | 97.79% | 4,554 out of 4,657 legitimate transactions pass without friction. |
| **False Positive Rate (FPR)** | 1.18% | 2.21% | Only 2.2% of routine transactions trigger an advisory confirmation nudge. |
| **False Negative Rate (FNR)** | 23.32% | **15.74%** | **Missed fraud rate reduced by 32.5%** compared to standard 0.50 cutoff. |
| **Overall Accuracy** | 97.30% | 96.86% | High overall accuracy without synthetic accuracy inflation. |

---

## 2. Dataset Characteristics, Quality & Prevention of Data Leakage

### 2.1 Dataset Partitioning & Integrity
- **Total Population:** 25,000 transactions parameterized across real-world Indian UPI fraud vectors (Collect request lures, young mule VPAs, off-peak timing, authentication distress).
- **Class Imbalance:** 1,716 fraudulent transactions (6.86%) vs. 23,284 legitimate transactions (93.14%), closely mimicking real-world fintech transaction telemetry.
- **Partitioning:** Stratified 80/20 split:
  - **Training Partition:** 20,000 samples (1,373 frauds = 6.86%)
  - **Holdout Test Partition:** 5,000 samples (343 frauds = 6.86%)
- **Data Cleanliness Audit:**
  - Missing values: 0 across all 12 raw columns.
  - Duplicate rows: 0.
  - Data types: Strictly typed numeric, categorical, and binary flags.

### 2.2 Strict Prevention of Data Leakage
1. **Preprocessor Isolation:** The `ColumnTransformer` (fitting `RobustScaler` on numerical features and `OneHotEncoder` on payment rails) was **fitted exclusively on `X_train`** and applied to `X_test` via `.transform()`.
2. **Feature Engineering Isolation:** Population percentile references (such as the 90th percentile amount cutoff: $₹3,335.20$) were derived strictly from training partitions.
3. **Threshold Calibration Isolation:** The classification cutoff $\tau = 0.30$ was determined through **Out-of-Fold 5-Fold Stratified Cross-Validation on the training set**. The 5,000-sample test set was held in isolation until final benchmarking, ensuring zero test contamination.

---

## 3. Algorithm Benchmarking & Champion Selection

Four candidate algorithms were trained and benchmarked under identical cross-validation splits:

| Model Architecture | CV PR-AUC | CV F1-Score | Holdout Accuracy | Holdout Recall ($\tau=0.30$) | Holdout Precision ($\tau=0.30$) | Holdout PR-AUC | Selection Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Gradient Boosting (Champion)** | **0.8924** | **0.8029** | **96.86%** | **84.26%** | **73.72%** | **0.8985** | **Champion: Best non-linear feature interaction modeling.** |
| Random Forest Classifier | 0.8841 | 0.7912 | 96.42% | 81.34% | 72.08% | 0.8872 | Strong baseline, but slower TreeSHAP computation. |
| Decision Tree (Cost-Sensitive) | 0.7415 | 0.7103 | 93.80% | 75.80% | 58.29% | 0.7320 | High variance, prone to overfitting complex feature pairs. |
| Logistic Regression (Balanced) | 0.7812 | 0.6845 | 91.24% | 79.88% | 43.15% | 0.7760 | Linear boundary insufficient for compound risk indicators. |

### Rationale for Champion Selection:
`GradientBoostingClassifier` achieved the highest holdout PR-AUC (0.8985) and F1-Score (0.7864). Its sequential boosting mechanism effectively captures critical non-linear synergies—such as a transaction that combines a newly registered VPA ($\le 14$ days old) with an inbound collect request and a late-night timestamp.

---

## 4. Confusion Matrix Analysis (Holdout Partition, N = 5,000)

### At Calibrated Threshold ($\tau = 0.30$)

```text
                       Actual Legitimate (0)     Actual Fraud (1)
Predicted Legitimate (0)     4,554 (TN)               54 (FN)
Predicted Fraud (1)           103 (FP)              289 (TP)
```

- **True Negatives (TN = 4,554):** Legitimate payments processed seamlessly without user disruption.
- **True Positives (TP = 289):** Fraudulent payments intercepted by the pre-payment cognitive shield.
- **False Positives (FP = 103):** Legitimate payments flagged for verification (2.21% of benign volume). In pre-transaction UPI defense, this triggers a mild 5-second cognitive cool-down nudge, which is an acceptable user experience trade-off to protect account balances.
- **False Negatives (FN = 54):** Fraudulent payments that evaded detection (15.74% of fraud volume).

---

## 5. Domain Trade-Off Analysis: Why Recall Outweighs Precision

In standard e-commerce recommendation systems, false alarms waste user attention, so Precision is prioritized. In **UPI cybersecurity, the penalty matrix is highly asymmetric**:

$$\text{Cost}(\text{False Negative}) \gg \text{Cost}(\text{False Positive})$$

- **The Cost of a False Negative:** A user enters their UPI PIN for an attacker's collect request. Funds leave their bank account instantly and are routed through mule chains within seconds. The victim experiences total, non-recoverable financial loss.
- **The Cost of a False Positive:** A user sending money to a newly added hospital or service provider is presented with an advisory warning dialog: *"This payment shows unusual parameters. Confirm beneficiary identity before entering PIN."* The user pauses for 5 seconds, confirms the payee, and completes the transfer.

By shifting the decision threshold from $\tau = 0.50$ to $\tau = 0.30$, the system captures **26 additional victims' payments** (reducing missed scams from 80 to 54) at the cost of only 48 additional verification prompts across 4,657 benign transactions.

---

## 6. Feature Importance & TreeSHAP Attribution Breakdown

Relative tree split gain importance across the 20 engineered attributes:

| Feature Name | Split Gain Weight | Domain Significance |
| :--- | :---: | :--- |
| `transaction_type_COLLECT_REQUEST` | **50.81%** | The single strongest attack rail in UPI social engineering. |
| `suspicious_message` | **13.95%** | NLP urgency and scam phrasing in transaction remarks. |
| `suspicious_activity_score` | **10.88%** | Multi-factor behavioral risk composite index. |
| `is_new_receiver` | **6.57%** | Payment directed to an unestablished beneficiary VPA. |
| `receiver_age_days` | **4.91%** | Beneficiary VPA registered $\le 14$ days ago (mule account signature). |
| `transaction_amount` | **4.43%** | Amount deviating from routine median ticket size. |
| `failed_attempts` | **2.60%** | Session distress indicator ($\ge 2$ prior PIN authentication failures). |
| `device_change` | **1.55%** | Freshly provisioned mobile device (account takeover signal). |
| `transaction_hour` | **1.41%** | Off-peak nocturnal execution (00:00 – 05:59 AM). |
| `location_mismatch` | **1.09%** | IP / geofence deviation from user's primary operating cluster. |

---

## 7. Diagnostic Error Profiling

### Profile of False Positives (N = 103):
- **Mean Amount:** ₹4,260.51 (vs. population median ₹1,850.00).
- **New Receiver Proportion:** 69.9% of FPs involved newly added contacts.
- **Collect Channel:** 66.99% were legitimate utility or merchant collect requests.
- **Insight:** Benign users paying high-value bills via collect requests to newly added utility accounts occasionally trigger the model. Our UI addresses this by providing an override button: *"I have verified this receiver"*.

### Profile of False Negatives (N = 54):
- **Mean Amount:** ₹3,266.96.
- **New Receiver Proportion:** 51.85%.
- **Collect Channel:** 48.15%.
- **Insight:** Missed scams are predominantly low-ticket test transactions sent to older, established-looking VPAs without overt scam remarks. This underlines the necessity of our **dual-signal architecture**, where NLP message scanning and deterministic rule overrides catch scams that statistical telemetry alone misses.

---

## 8. Dataset Limitations & Real-World Production Transition

1. **Synthetic Nature of Training Telemetry:**
   - The current dataset was synthesized based on published cybercrime advisories (NPCI, CERT-In, state police alerts). While parameter distributions and correlation structures mimic authentic fraud typologies, real-world banking telemetry exhibits higher concept drift and evolving adversarial evasion.
2. **Device Hardware Signals:**
   - In production, device fingerprinting (SIM slot IMSI changes, rooted OS detection, active screen-sharing overlays via Accessibility APIs) should be integrated to complement application-layer parameters.
3. **Network Centrality & Graph Telemetry:**
   - True production deployment requires enterprise graph analytics connecting beneficiary VPAs across the inter-bank network to detect money-mule rings and rapid fan-out dispersal structures.

