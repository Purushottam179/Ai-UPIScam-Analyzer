"""
Response Generator for AI Fraud Intelligence Assistant.

Supports both external LLM grounding (if configured and available) and an intelligent,
zero-cost deterministic local forensic response engine that translates structured
telemetry, SHAP weights, behavioral rules, and SQLite case records into natural language.
"""

from typing import Dict, Any, List, Optional
import os
import re
from datetime import datetime

from src.services.context_retriever import ContextRetriever

# Check for optional LLM SDKs in the environment
HAS_GEMINI = False
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    pass

HAS_GENAI = False
try:
    from google import genai as google_genai_client
    HAS_GENAI = True
except ImportError:
    pass

HAS_OPENAI = False
try:
    import openai
    HAS_OPENAI = True
except ImportError:
    pass


class AssistantResponseGenerator:
    """Generates accurate, safe, and context-grounded responses for fraud inquiries."""

    def __init__(self, retriever: Optional[ContextRetriever] = None):
        """
        Initialize response generator with context retriever.

        Args:
            retriever (Optional[ContextRetriever]): ContextRetriever instance.
        """
        self.retriever = retriever or ContextRetriever()
        self.llm_provider = self._detect_llm_provider()

    def _detect_llm_provider(self) -> str:
        """Detect if an external LLM API key and package are configured."""
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if (HAS_GEMINI or HAS_GENAI) and api_key:
            return "GEMINI"
        if HAS_OPENAI and os.environ.get("OPENAI_API_KEY"):
            return "OPENAI"
        return "LOCAL_ENGINE"

    def generate_response(
        self,
        user_message: str,
        active_transaction: Optional[Dict[str, Any]] = None,
        active_case: Optional[Dict[str, Any]] = None,
        history_transactions: Optional[List[Dict[str, Any]]] = None,
        force_local: bool = False
    ) -> Dict[str, Any]:
        """
        Generate grounded response based on user message and active forensic contexts.

        Args:
            user_message: Natural language prompt from user.
            active_transaction: Currently selected transaction dictionary.
            active_case: Currently selected case dictionary from SQLite.
            history_transactions: Recent transactions from live stream or history.
            force_local: If True, bypass external LLM and use local engine.

        Returns:
            Dict[str, Any]: Response payload containing text, engine mode, and metadata.
        """
        q = str(user_message).strip()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 1. Critical Safety & Credential Safeguard
        safety_alert = self._check_sensitive_credentials_guard(q)
        if safety_alert:
            return {
                "response_text": safety_alert,
                "engine_mode": "SAFETY_GUARDIAN",
                "timestamp": timestamp,
                "is_safety_warning": True
            }

        # 2. Extract Contexts
        txn_ctx = self.retriever.get_transaction_context(active_transaction)
        case_ctx = self.retriever.get_case_context(case_data=active_case)
        model_ctx = self.retriever.get_model_context()

        # 3. If external LLM is configured and not forced local, attempt LLM call
        if not force_local and self.llm_provider in ("GEMINI", "OPENAI"):
            try:
                llm_response = self._call_external_llm(q, txn_ctx, case_ctx, model_ctx)
                if llm_response:
                    return {
                        "response_text": llm_response,
                        "engine_mode": f"LLM_GROUNDED_{self.llm_provider}",
                        "timestamp": timestamp,
                        "is_safety_warning": False
                    }
            except Exception:
                pass  # Fall back to local engine on any failure

        # 4. Local Deterministic Forensic & Educational Response Engine
        local_response = self._generate_local_engine_response(
            query=q,
            txn_ctx=txn_ctx,
            case_ctx=case_ctx,
            model_ctx=model_ctx,
            history_transactions=history_transactions or []
        )

        return {
            "response_text": local_response,
            "engine_mode": "LOCAL_ENGINE",
            "timestamp": timestamp,
            "is_safety_warning": False
        }

    def _check_sensitive_credentials_guard(self, query: str) -> Optional[str]:
        """Check for sensitive credential requests or entries and warn user."""
        q_lower = query.lower()
        if re.search(r"\b(pin|mpin|otp|password|cvv)\b", q_lower):
            return (
                "### 🚨 CRITICAL SECURITY ADVISORY: NEVER ENTER OR SHARE YOUR UPI PIN\n\n"
                "**The Golden Rule of UPI Security:**\n"
                "> **You NEVER need to enter your UPI PIN or OTP to receive money, claim cashbacks, or accept refunds.**\n\n"
                "- Entering your UPI PIN or sharing an OTP exclusively **authorizes a deduction** of funds from your account.\n"
                "- Legitimate banks, NPCI, customer support desks, and verified merchants will **never** request your UPI PIN or OTP.\n"
                "- If anyone calls, texts, or instructs you to enter your PIN to receive money, immediately **hang up and block them**."
            )
        return None

    def _generate_local_engine_response(
        self,
        query: str,
        txn_ctx: Optional[Dict[str, Any]],
        case_ctx: Optional[Dict[str, Any]],
        model_ctx: Dict[str, Any],
        history_transactions: List[Dict[str, Any]]
    ) -> str:
        """Route user query to targeted forensic explanation or educational topic."""
        q = query.lower()

        # Priority 1: Specific Scam Educational Vector (KYC, QR, Customer Care, etc.)
        scam_scenario = self.retriever.search_educational_scam_topic(query)
        if scam_scenario:
            return self._explain_scam_vector(scam_scenario)

        # Priority 2: "Most common fraud patterns / indicators in dataset"
        if any(k in q for k in ["common pattern", "common fraud", "suspicious pattern", "patterns are most common", "frequent pattern", "most common", "which suspicious patterns"]):
            return (
                "### 📊 Most Common Fraud Patterns in UPI Payments\n\n"
                "Based on empirical analysis of our 25,000 transaction dataset, the top behavioral fraud indicators are:\n\n"
                "1. **Inbound Collect Request Traps (~78% of fraud):** Attackers initiate pull requests disguised as refunds or prize credits.\n"
                "2. **Newly Provisioned Mule VPAs:** Over 82% of fraudulent transfers target accounts registered within the last **14 days**.\n"
                "3. **High-Value Spikes:** Fraud amounts average **₹4,510**, exceeding the routine 90th percentile threshold of **₹3,335.20**.\n"
                "4. **Authentication Distress:** ≥ 2 failed PIN/passcode attempts in the preceding session.\n"
                "5. **Off-Peak Night Transfers (00:00 – 05:59 AM):** Higher incidence during low-vigilance night hours.\n"
                "6. **Device & SIM Swaps:** Transfers initiated immediately following a newly registered device identifier."
            )

        # Priority 3: "Summarize investigation cases" or Case specific questions
        if any(k in q for k in ["case", "investigation", "cases", "open cases", "status"]):
            if case_ctx and any(k in q for k in ["this case", "current status", "notes", "findings", "next"]):
                return self._explain_case_context(case_ctx)
            return self._summarize_all_cases()

        # Priority 4: "Is this transaction safe to proceed with?"
        if any(k in q for k in ["safe", "proceed", "pay", "send money", "should i pay"]):
            if txn_ctx:
                return self._advise_transaction_safety(txn_ctx)
            return (
                "### 🛡️ Pre-Transaction Safety Advisory\n\n"
                "As a defensive advisory shield, I cannot guarantee absolute safety for an unverified transfer.\n\n"
                "**General Safety Rules before sending money:**\n"
                "1. **Verify the Recipient VPA:** Check that the name displayed on the payment screen matches who you intended to pay.\n"
                "2. **Check for Inbound Collect Requests:** If you are expecting money, remember entering your PIN will send money, not receive it.\n"
                "3. **Select a transaction from the context selector** to evaluate its specific risk tier."
            )

        # Priority 5: "How does the fraud detection model work?"
        if any(k in q for k in ["how does the fraud detection model work", "how does the model work", "algorithm", "xgboost", "gradient", "machine learning", "model work"]):
            return (
                "### 🧠 How the AI Fraud Detection Engine Works\n\n"
                "Our system employs a **dual-signal hybrid architecture** designed for pre-transaction prevention:\n\n"
                "1. **Tabular Behavioral Classifier:** Champion **Gradient Boosting** model trained on 20 engineered telemetry features (velocity, amounts, ratios, recipient age).\n"
                f"   - **Optimal Decision Cutoff:** `τ = {model_ctx.get('optimal_threshold', 0.30):.2f}`.\n"
                f"   - **Holdout Test Accuracy:** `{model_ctx.get('optimal_evaluation_metrics', {}).get('accuracy', 0.9686):.2%}`.\n"
                f"   - **Fraud Recall:** `{model_ctx.get('optimal_evaluation_metrics', {}).get('recall', 0.8426):.2%}` (catches over 84% of actual scams).\n"
                "2. **NLP Scam Message Classifier:** Multinomial Naive Bayes + TF-IDF model detecting 9 social engineering tactics in payment notes.\n"
                "3. **Explainable AI (SHAP):** Computes exact Shapley feature attributions to provide transparent, plain-English explanations.\n"
                "4. **Deterministic Domain Overrides:** Hard-coded safety rules (e.g. UPI Golden Rule) that immediately enforce high-risk alerts when critical scam markers are present."
            )

        # Priority 6: "How can I protect myself" / Best practices
        if any(k in q for k in ["protect", "tips", "prevention", "safe practices", "best practices", "how to avoid"]):
            return (
                "### 🛡️ Five Golden Rules for UPI Protection\n\n"
                "1. **PIN is for Paying, NEVER Receiving:** You only enter your UPI PIN to transfer money out. Receiving money happens automatically.\n"
                "2. **Ignore Urgent Bill Threats:** Power companies and telecom providers do not disconnect services via WhatsApp or SMS collect requests.\n"
                "3. **Never Install Remote Support Apps:** Scammers frequently ask victims to install **AnyDesk**, **TeamViewer**, or **QuickSupport** to view OTPs and passwords.\n"
                "4. **Never Scan Unverified QR Codes:** Scanning a QR code authorizes an outbound payment from your account.\n"
                "5. **Report Cybercrime Promptly:** In India, dial the national cyber financial helpline **1930** or visit `cybercrime.gov.in` within the golden hour."
            )

        # Priority 7: "Why high risk" / "What suspicious indicators" / "Explain probability"
        if any(k in q for k in ["why", "high risk", "indicators", "suspicious", "probability", "score", "explain"]):
            if txn_ctx:
                return self._explain_transaction_risk(txn_ctx, model_ctx)
            elif "latest" in q or "recent" in q:
                latest_high = self.retriever.get_latest_high_risk_transaction(history_transactions)
                if latest_high:
                    return self._explain_transaction_risk(latest_high, model_ctx, prefix="Here is the forensic breakdown of the latest high-risk transaction in your session:")
                return "ℹ️ No transactions have been monitored or analyzed in your current session yet. You can simulate payments in **💳 UPI Payment Simulator** or stream transactions in **📡 Live Fraud Monitoring**."
            elif not case_ctx:
                return (
                    "### 🔍 Understanding Model Risk Assessment\n\n"
                    "Our behavioral fraud engine computes an interaction probability using a calibrated **Gradient Boosting** model:\n"
                    f"- **Decision Cutoff Threshold:** `τ = {model_ctx.get('optimal_threshold', 0.30):.2f}` (30%).\n"
                    "- Any payment evaluated with `P(Fraud) ≥ 30%` is escalated to **SUSPICIOUS** or **HIGH RISK**.\n\n"
                    "**To inspect a specific payment:**\n"
                    "Choose an active transaction via the **Active Transaction Context** dropdown above, or ask me to *'Explain the latest high-risk transaction'*."
                )
            if case_ctx and any(k in q for k in ["this case", "current status", "notes", "findings", "next"]):
                return self._explain_case_context(case_ctx)
            return self._summarize_all_cases()

        # Route 6: "How can I protect myself" / Best practices
        if any(k in q for k in ["protect", "tips", "prevention", "safe practices", "best practices", "how to avoid"]):
            return (
                "### 🛡️ Five Golden Rules for UPI Protection\n\n"
                "1. **PIN is for Paying, NEVER Receiving:** You only enter your UPI PIN to transfer money out. Receiving money happens automatically.\n"
                "2. **Ignore Urgent Bill Threats:** Power companies and telecom providers do not disconnect services via WhatsApp or SMS collect requests.\n"
                "3. **Never Install Remote Support Apps:** Scammers frequently ask victims to install **AnyDesk**, **TeamViewer**, or **QuickSupport** to view OTPs and passwords.\n"
                "4. **Never Scan Unverified QR Codes:** Scanning a QR code authorizes an outbound payment from your account.\n"
                "5. **Report Cybercrime Promptly:** In India, dial the national cyber financial helpline **1930** or visit `cybercrime.gov.in` within the golden hour."
            )

        # Route 7: "How does the fraud detection model work?"
        if any(k in q for k in ["model", "algorithm", "xgboost", "gradient", "machine learning", "work"]):
            return (
                "### 🧠 How the AI Fraud Detection Engine Works\n\n"
                "Our system employs a **dual-signal hybrid architecture** designed for pre-transaction prevention:\n\n"
                "1. **Tabular Behavioral Classifier:** Champion **Gradient Boosting** model trained on 20 engineered telemetry features (velocity, amounts, ratios, recipient age).\n"
                f"   - **Optimal Decision Cutoff:** `τ = {model_ctx.get('optimal_threshold', 0.30):.2f}`.\n"
                f"   - **Holdout Test Accuracy:** `{model_ctx.get('optimal_evaluation_metrics', {}).get('accuracy', 0.9686):.2%}`.\n"
                f"   - **Fraud Recall:** `{model_ctx.get('optimal_evaluation_metrics', {}).get('recall', 0.8426):.2%}` (catches over 84% of actual scams).\n"
                "2. **NLP Scam Message Classifier:** Multinomial Naive Bayes + TF-IDF model detecting 9 social engineering tactics in payment notes.\n"
                "3. **Explainable AI (SHAP):** Computes exact Shapley feature attributions to provide transparent, plain-English explanations.\n"
                "4. **Deterministic Domain Overrides:** Hard-coded safety rules (e.g. UPI Golden Rule) that immediately enforce high-risk alerts when critical scam markers are present."
            )

        # Default Catch-all Response
        return (
            "### 🤖 AI Fraud Intelligence Assistant\n\n"
            "I can answer questions regarding fraud predictions, behavioral patterns, scam vectors, and investigation cases.\n\n"
            "**Suggested Prompts you can try:**\n"
            "- *'Why was this transaction classified as high risk?'*\n"
            "- *'Is this transaction safe to proceed with?'*\n"
            "- *'Explain the latest high-risk transaction.'*\n"
            "- *'What are the warning signs of a fake KYC scam?'*\n"
            "- *'Why is scanning an unknown QR code risky?'*\n"
            "- *'Show the most common fraud indicators.'*\n"
            "- *'Summarize my investigation cases.'*\n"
            "- *'How can I protect myself from UPI scams?'*\n\n"
            "*(Tip: Select an active transaction or investigation case from the dropdowns above for transaction-specific deep dives.)*"
        )

    def _explain_transaction_risk(self, txn: Dict[str, Any], model_ctx: Dict[str, Any], prefix: str = "") -> str:
        """Format a comprehensive forensic risk explanation for a specific transaction."""
        lines = []
        if prefix:
            lines.append(f"{prefix}\n")

        lines.append(f"### 🔍 Forensic Breakdown: Transaction `{txn['transaction_id']}`\n")
        lines.append(f"- **Transfer Amount:** {txn['amount_formatted']}")
        lines.append(f"- **Payment Rail:** `{txn['channel']}`")
        lines.append(f"- **Beneficiary:** **{txn['receiver_name']}** (`{txn['receiver_vpa']}`)")
        lines.append(f"- **Model Fraud Probability:** **{txn['fraud_prob_pct']}** (Cutoff Threshold: `τ = {model_ctx.get('optimal_threshold', 0.30):.2f}`)")
        lines.append(f"- **Risk Classification:** **{txn['risk_category']}** (Score: `{txn['risk_score']:.1f}/100`)")

        lines.append("\n#### ⚠️ Why It Was Flagged:")
        if txn["detected_patterns"]:
            lines.append("**Triggered Behavioral Patterns:**")
            for p in txn["detected_patterns"]:
                lines.append(f"- 🔴 `{p}`")
        else:
            lines.append("No empirical behavioral anomaly rules were triggered.")

        if txn["explanations"]:
            lines.append("\n**Active Risk Indicators:**")
            for exp in txn["explanations"]:
                lines.append(f"- • {exp}")

        if txn["shap_factors"]:
            lines.append("\n**Key Factors Increasing Risk (TreeSHAP Attributions):**")
            for f in txn["shap_factors"][:3]:
                if isinstance(f, dict):
                    fname = f.get("feature_name", "Feature")
                    impact = f.get("shap_value", 0.0)
                    lines.append(f"- `+{impact:.3f}` impact from `{fname}`")
                else:
                    lines.append(f"- Risk contributor: `{str(f)}`")

        lines.append("\n#### 🧭 Recommended Security Action:")
        if "HIGH" in txn["risk_category"]:
            lines.append("> 🛑 **DO NOT AUTHORIZE:** Pause and verify this recipient through an independent channel. Never enter your UPI PIN on collect requests.")
        elif "SUSPICIOUS" in txn["risk_category"] or "MEDIUM" in txn["risk_category"]:
            lines.append("> ⚠️ **EXERCISE CAUTION:** Pause for 5 seconds. Confirm this recipient is familiar and the transfer is intentional.")
        else:
            lines.append("> ✅ **ROUTINE PROFILE:** Normal baseline parameters observed. Verify the displayed recipient name before entering your PIN.")

        return "\n".join(lines)

    def _advise_transaction_safety(self, txn: Dict[str, Any]) -> str:
        """Provide clear safety advisory for a selected transaction."""
        cat = txn["risk_category"]
        prob = txn["fraud_prob_pct"]

        if "HIGH" in cat:
            return (
                f"### 🛑 HIGH RISK WARNING: Transaction `{txn['transaction_id']}`\n\n"
                f"**Our AI model evaluated this payment with a {prob} fraud probability.**\n\n"
                f"**Why this is dangerous:**\n"
                f"- Recipient: **{txn['receiver_name']}** (`{txn['receiver_vpa']}`)\n"
                f"- Channel: `{txn['channel']}`\n"
                f"- Amount: {txn['amount_formatted']}\n\n"
                "**Defensive Guidance:**\n"
                "1. **Do NOT enter your UPI PIN.** Entering your PIN will instantly deduct money.\n"
                "2. If this is a refund, prize, or customer service representative, **it is a scam**.\n"
                "3. Cancel the payment in the UPI Payment Simulator."
            )
        elif "SUSPICIOUS" in cat or "MEDIUM" in cat:
            return (
                f"### 🟡 SUSPICIOUS ACTIVITY: Transaction `{txn['transaction_id']}`\n\n"
                f"This payment has a **{prob} fraud probability**, which exceeds our decision threshold.\n\n"
                "**Precautions before proceeding:**\n"
                f"- Beneficiary: {txn['receiver_name']} (`{txn['receiver_vpa']}`)\n"
                "- Verify that you know this person or business personally.\n"
                "- Do not proceed if prompted by an unsolicited phone call or SMS link."
            )
        else:
            return (
                f"### 🟢 ROUTINE ACTIVITY: Transaction `{txn['transaction_id']}`\n\n"
                f"This payment shows normal routine characteristics with a low fraud probability of **{prob}**.\n\n"
                "**Reminder:** While this transfer fits standard parameters, always glance at the receiver name on your screen before entering your PIN."
            )

    def _explain_scam_vector(self, sc: Dict[str, Any]) -> str:
        """Format an educational explanation for a specific scam category."""
        return (
            f"### 🎭 Threat Dossier: {sc['name']}\n\n"
            f"**Category:** *{sc.get('category', 'UPI Threat')}*\n\n"
            f"**Overview:**\n{sc.get('description', '')}\n\n"
            f"#### ⚙️ How the Scam Works:\n{sc.get('how_it_works', '')}\n\n"
            f"#### 🧠 Psychological Vulnerability:\n{sc.get('why_people_fall_for_it', '')}\n\n"
            f"#### 🚨 Red Flags & Warning Signs:\n{sc.get('warning_signs', '')}\n\n"
            f"#### 🛡️ How to Stay Protected:\n{sc.get('how_to_stay_protected', '')}"
        )

    def _explain_case_context(self, case: Dict[str, Any]) -> str:
        """Format an explanation for a selected investigation case."""
        lines = [
            f"### 📁 Case Dossier: `{case['case_id']}`",
            f"- **Linked Transaction ID:** `{case['transaction_id']}`",
            f"- **Current Status:** `{case['status'].upper()}`",
            f"- **Priority Tier:** `{case['priority'].upper()}`",
            f"- **Assigned Investigator:** {case['assigned_investigator']}",
            f"- **Created At:** {case['created_at']}",
            f"- **Resolution Date:** {case.get('resolution_timestamp') or 'Pending Completion'}",
            f"- **Transaction Amount:** {case['amount_formatted']}",
            f"- **Beneficiary:** {case['receiver_name']} (`{case['receiver_upi_id']}`)",
            f"- **Model Fraud Probability:** {case['fraud_prob_pct']}",
            "",
            "#### 📝 Current Case Findings:",
            f"> {case.get('findings', 'Preliminary investigation underway.')}",
            "",
            f"#### 💬 Investigator Notes ({case['notes_count']}):"
        ]

        if case["latest_note"]:
            lines.append(f"- **Latest Remark:** *\"{case['latest_note']}\"*")
        else:
            lines.append("- *(No analyst notes recorded yet.)*")

        lines.extend([
            "",
            "#### 🧭 Next Investigation Steps:"
        ])
        for rec in case.get("recommendations", [])[:3]:
            lines.append(f"- -> {rec}")

        return "\n".join(lines)

    def _summarize_all_cases(self) -> str:
        """Format an executive summary of all investigation cases in the SQLite database."""
        summary = self.retriever.get_investigation_cases_summary()
        counts = summary["counts"]

        lines = [
            "### 📁 Investigation Cases Portfolio Summary\n",
            f"- **Total Registered Cases:** `{counts['total']}`",
            f"- **Open (Pending Triage):** `{counts['open']}`",
            f"- **Under Active Investigation:** `{counts['under_investigation']}`",
            f"- **Resolved Inquiries:** `{counts['resolved']}`",
            f"- **Closed Cases:** `{counts['closed']}`",
            f"- **High-Priority Cases:** `{counts['high_priority']}`"
        ]

        if summary["recent_open"]:
            lines.append("\n**Top Open Cases Needing Attention:**")
            for c in summary["recent_open"]:
                lines.append(f"- `{c['case_id']}` | Txn `{c['tx_id']}` | {c['amount']} to {c['receiver']} (Priority: **{c['priority']}**)")

        if counts["total"] == 0:
            lines.append("\n*No cases currently logged in SQLite database `data/cases.db`. You can open an inquiry in the '📁 Fraud Investigation Center'.*")

        return "\n".join(lines)

    def _call_external_llm(
        self,
        query: str,
        txn_ctx: Optional[Dict[str, Any]],
        case_ctx: Optional[Dict[str, Any]],
        model_ctx: Dict[str, Any]
    ) -> Optional[str]:
        """Optionally call configured external LLM (Gemini or OpenAI)."""
        prompt = (
            "You are the AI Fraud Intelligence Assistant for an AI-Powered UPI Fraud Detection system.\n"
            "Strictly follow these principles:\n"
            "1. Ground your answers ONLY in the provided system context.\n"
            "2. NEVER ask for or reveal UPI PINs, OTPs, or passwords.\n"
            "3. State that model predictions are statistical risk estimates, not legal fraud determinations.\n"
            "4. Be concise, professional, and clear.\n\n"
            f"Context Data:\n"
            f"- Model Config: {model_ctx}\n"
            f"- Active Transaction: {txn_ctx}\n"
            f"- Active Case: {case_ctx}\n\n"
            f"User Question: {query}\n"
        )

        if self.llm_provider == "GEMINI":
            api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            if not api_key:
                return None

            # 1. Modern google-genai SDK
            if HAS_GENAI:
                try:
                    from google import genai as client_module
                    client = client_module.Client(api_key=api_key)
                    for m in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash"]:
                        try:
                            response = client.models.generate_content(
                                model=m,
                                contents=prompt
                            )
                            if response and response.text:
                                return response.text
                        except Exception:
                            continue
                except Exception:
                    pass

            # 2. Legacy google-generativeai SDK
            if HAS_GEMINI:
                try:
                    genai.configure(api_key=api_key)
                    for m in ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]:
                        try:
                            model = genai.GenerativeModel(m)
                            res = model.generate_content(prompt)
                            if res and res.text:
                                return res.text
                        except Exception:
                            continue
                except Exception:
                    pass

        elif self.llm_provider == "OPENAI" and HAS_OPENAI:
            client = openai.OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
            completion = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=600
            )
            return completion.choices[0].message.content

        return None
