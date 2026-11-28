# Visual Documentation & Screenshot Checklist: AI-Powered UPI Fraud Shield

This directory stores visual documentation and UI captures of the **AI-Powered UPI Fraud Detection System** in operation.

---

## 📸 1. Required Screenshot Catalog & Checklist

The following 8 core views represent the full capability of the cybersecurity defense suite. When capturing screenshots, save them with the exact filenames listed below.

- [ ] **`01_home_dashboard.png`**  
  **View**: `🏠 Home Dashboard`  
  **Key Elements**: Executive KPI metric cards (Total Protected, Fraud Blocked Rate, Average Latency), Live System Readiness indicator, Threat Category Donut Chart, and Recent High-Risk Interceptions.
  
- [ ] **`02_transaction_analyzer.png`**  
  **View**: `⚡ Transaction Risk Analyzer`  
  **Key Elements**: Transaction input parameters (Amount, VPA Age, Velocity, Payment Rail), Risk Tier Gauge (Safe / Moderate / High), Probability Distribution, and the 5-Second Pre-Transaction Cognitive Cool-Down Warning Nudge.

- [ ] **`03_message_checker.png`**  
  **View**: `💬 AI Scam Message Checker`  
  **Key Elements**: Raw message text input, NLP Scam Probability score, Forensic Tactic Classification (e.g., Fake Electricity Disconnection, Inbound Collect Trap), and highlighted red-flag keywords.

- [ ] **`04_explainable_ai.png`**  
  **View**: `🧠 Explainable AI Insights`  
  **Key Elements**: TreeSHAP Waterfall plot attributing risk contribution to individual features, Global Feature Importance chart, and human-readable plain-English risk driver summaries.

- [ ] **`05_fraud_intelligence.png`**  
  **View**: `🕵️ Fraud Intelligence Center`  
  **Key Elements**: Suspicious pattern anomaly detector, Mule Account Velocity Drain indicators, and Network Relationship Graph showing clustered fraudulent VPAs.

- [ ] **`06_live_monitoring.png`**  
  **View**: `📡 Live Fraud Monitoring`  
  **Key Elements**: Simulated Security Operations Center (SOC) live transaction stream, Pause/Resume toggle, Real-Time Risk Distribution, and Alert Triage Console.

- [ ] **`07_investigation_center.png`**  
  **View**: `📁 Fraud Investigation Center`  
  **Key Elements**: Case Management Dashboard, Priority Filtering (High, Medium, Low), Case Detail Drawer with forensic timeline audit trail, investigator notes, and PDF case report generator.

- [ ] **`08_ai_assistant.png`**  
  **View**: `🤖 AI Fraud Assistant`  
  **Key Elements**: Natural-language conversational interface, prompt injection / credential guardian defenses ("Golden Rule of UPI"), and explainable fraud intelligence Q&A.

---

## 🛠️ 2. Capture Specifications & Guidelines

To maintain professional consistency:

1. **Resolution**: 1920 × 1080 (Full HD) or 2560 × 1440 (QHD) at 100% display scaling.
2. **Browser Presentation**:
   - Use Google Chrome, Microsoft Edge, or Mozilla Firefox.
   - Hide the browser bookmarks bar (`Ctrl + Shift + B`).
   - Use Fullscreen mode (`F11`) or maximize the window to capture the entire interface without desktop background artifacts.
3. **Application State**:
   - Ensure the sidebar is expanded for context or collapsed if focusing strictly on wide data tables.
   - Use the pre-populated sample test cases to demonstrate active threat detection rather than empty states.
4. **Color Palette & Theme**:
   - The application enforces a dark navy fintech cybersecurity theme (`#0A1128` background, `#00E5FF` cyan highlights, `#0052FF` primary accents). Ensure no third-party browser plugins distort CSS colors.
5. **Format & Compression**:
   - Save directly as 24-bit PNG files.

---

## 🚀 3. How to Capture Screenshots Locally

1. **Launch the local Streamlit application**:
   ```powershell
   streamlit run app.py
   ```
2. **Open your browser at**:
   `http://localhost:8501`
3. **Capture each view**:
   - Navigate to each of the 8 pages listed in the checklist.
   - Trigger a sample analysis (e.g. click "⚡ Analyze Transaction" or "🛡️ Analyze SMS Alert").
   - Capture the screen using `Win + Shift + S` (Windows Snipping Tool) or the browser DevTools command `Capture full size screenshot` (`Ctrl + Shift + P` -> `Capture full size screenshot`).
4. **Save to this directory**:
   Save each file into `docs/screenshots/<filename>.png`.
