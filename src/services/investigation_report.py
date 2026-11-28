"""
Fraud Investigation Case Report Generator.

Generates formal audit dossiers and executive summaries for individual fraud cases
in PDF, CSV, and plain-text formats.
Includes complete case telemetry, machine learning risk assessment, behavioral patterns,
investigator notes, activity timelines, and final findings.
"""

from typing import Dict, Any, List, Optional
import io
import csv
from datetime import datetime

try:
    from fpdf import FPDF
    HAS_FPDF = True
except ImportError:
    HAS_FPDF = False


class InvestigationReportGenerator:
    """Generates multi-format investigation case reports for compliance and auditing."""

    @staticmethod
    def generate_csv_report(
        case: Dict[str, Any],
        notes: List[Dict[str, Any]],
        timeline: List[Dict[str, Any]]
    ) -> str:
        """
        Export complete case dossier as a structured multi-section CSV string.

        Args:
            case: Case dictionary from CaseDatabase.
            notes: List of note dictionaries.
            timeline: List of timeline dictionaries.

        Returns:
            str: CSV formatted string.
        """
        output = io.StringIO()
        writer = csv.writer(output)

        # 1. Header & Metadata
        writer.writerow(["=== FRAUD INVESTIGATION CASE DOSSIER ==="])
        writer.writerow(["Report Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
        writer.writerow(["Case ID", case.get("case_id")])
        writer.writerow(["Transaction ID", case.get("transaction_id")])
        writer.writerow(["Status", case.get("status")])
        writer.writerow(["Priority", case.get("priority")])
        writer.writerow(["Assigned Investigator", case.get("assigned_investigator")])
        writer.writerow(["Created At", case.get("created_at")])
        writer.writerow(["Last Updated", case.get("updated_at")])
        writer.writerow(["Resolution Time", case.get("resolution_timestamp") or "N/A"])
        writer.writerow([])

        # 2. Transaction Telemetry
        writer.writerow(["=== TRANSACTION TELEMETRY ==="])
        writer.writerow(["Parameter", "Value"])
        writer.writerow(["Amount (INR)", f"Rs. {case.get('transaction_amount', 0.0):,.2f}"])
        writer.writerow(["Transaction Rail", case.get("transaction_type")])
        writer.writerow(["Receiver Name", case.get("receiver_name")])
        writer.writerow(["Receiver UPI ID", case.get("receiver_upi_id")])
        writer.writerow([])

        # 3. AI Risk Scoring & Detection
        writer.writerow(["=== AI FRAUD RISK EVALUATION ==="])
        writer.writerow(["Metric", "Assessment"])
        writer.writerow(["Model Fraud Probability", f"{case.get('fraud_probability', 0.0):.2%}"])
        writer.writerow(["Risk Category", case.get("risk_category")])
        writer.writerow(["Risk Score (0-100)", case.get("risk_score")])
        writer.writerow(["Decision Threshold", "tau = 0.30"])
        writer.writerow([])

        # 4. Behavioral Patterns
        writer.writerow(["=== DETECTED BEHAVIORAL THREAT PATTERNS ==="])
        patterns = case.get("detected_patterns", [])
        if patterns:
            for p in patterns:
                writer.writerow(["Pattern Triggered", p])
        else:
            writer.writerow(["Pattern Status", "No behavioral anomaly signatures triggered."])
        writer.writerow([])

        # 5. Explanations & Recommendations
        writer.writerow(["=== DEFENSIVE RECOMMENDATIONS ==="])
        for r in case.get("recommendations", []):
            writer.writerow(["Action Item", r])
        writer.writerow([])

        # 6. Formal Findings
        writer.writerow(["=== FORMAL INVESTIGATION FINDINGS ==="])
        writer.writerow(["Conclusion", case.get("findings", "Pending completion.")])
        writer.writerow([])

        # 7. Investigator Notes Log
        writer.writerow(["=== INVESTIGATOR NOTES LOG ==="])
        writer.writerow(["Note ID", "Timestamp", "Author", "Note Text"])
        for n in notes:
            writer.writerow([n.get("id"), n.get("timestamp"), n.get("author"), n.get("note_text")])
        writer.writerow([])

        # 8. Activity Timeline
        writer.writerow(["=== CASE ACTIVITY TIMELINE ==="])
        writer.writerow(["Timeline ID", "Timestamp", "Action Type", "Actor", "Description"])
        for t in timeline:
            writer.writerow([t.get("id"), t.get("timestamp"), t.get("action_type"), t.get("actor"), t.get("description")])

        return output.getvalue()

    @staticmethod
    def generate_text_report(
        case: Dict[str, Any],
        notes: List[Dict[str, Any]],
        timeline: List[Dict[str, Any]]
    ) -> str:
        """
        Export case dossier as a clean, monospace formatted text summary.

        Args:
            case: Case dictionary from CaseDatabase.
            notes: List of note dictionaries.
            timeline: List of timeline dictionaries.

        Returns:
            str: Formatted plain-text dossier.
        """
        cid = case.get("case_id", "UNKNOWN-CASE")
        txid = case.get("transaction_id", "UNKNOWN-TXN")
        amount = case.get("transaction_amount", 0.0)
        prob = case.get("fraud_probability", 0.0)
        risk_cat = case.get("risk_category", "UNKNOWN")

        lines = [
            "================================================================================",
            "                      AI-POWERED UPI FRAUD SHIELD                               ",
            "                FORMAL INCIDENT INVESTIGATION CASE REPORT                       ",
            "================================================================================",
            f" Report Generated : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f" Case Identifier  : {cid}",
            f" Linked Txn ID    : {txid}",
            f" Case Status      : {case.get('status', 'Open').upper()}",
            f" Priority Level   : {case.get('priority', 'Medium').upper()}",
            f" Lead Analyst     : {case.get('assigned_investigator', 'Unassigned')}",
            f" Opened At        : {case.get('created_at')}",
            f" Last Updated     : {case.get('updated_at')}",
            f" Resolution Date  : {case.get('resolution_timestamp') or 'Pending'}",
            "--------------------------------------------------------------------------------",
            " 1. TRANSACTION TELEMETRY",
            "--------------------------------------------------------------------------------",
            f"   Amount          : Rs. {amount:,.2f}",
            f"   Payment Channel : {case.get('transaction_type', 'P2P')}",
            f"   Beneficiary     : {case.get('receiver_name', 'Unknown')}",
            f"   Recipient VPA   : {case.get('receiver_upi_id', 'unknown@upi')}",
            "--------------------------------------------------------------------------------",
            " 2. MACHINE LEARNING & RISK ASSESSMENT",
            "--------------------------------------------------------------------------------",
            f"   Model Fraud Probability : {prob:.2%}",
            f"   Risk Tier Rating        : {risk_cat}",
            f"   Composite Risk Score    : {case.get('risk_score', 0.0):.1f} / 100.0",
            f"   Calibrated Decision Cutoff : tau = 0.30",
            "",
            "   Risk Factors Identified:",
        ]

        exps = case.get("model_explanation", [])
        if exps:
            for exp in exps:
                lines.append(f"   * {exp}")
        else:
            lines.append("   * Normal baseline routine transfer profile.")

        lines.extend([
            "",
            "--------------------------------------------------------------------------------",
            " 3. BEHAVIORAL ANOMALY PATTERNS",
            "--------------------------------------------------------------------------------"
        ])
        patterns = case.get("detected_patterns", [])
        if patterns:
            for p in patterns:
                lines.append(f"   [!] {p}")
        else:
            lines.append("   [OK] No multi-factor behavioral anomalies detected.")

        lines.extend([
            "",
            "--------------------------------------------------------------------------------",
            " 4. INVESTIGATION RECOMMENDATIONS",
            "--------------------------------------------------------------------------------"
        ])
        for rec in case.get("recommendations", []):
            lines.append(f"   -> {rec}")

        lines.extend([
            "",
            "--------------------------------------------------------------------------------",
            " 5. FORMAL CASE FINDINGS",
            "--------------------------------------------------------------------------------",
            f"   {case.get('findings', 'Investigation active. No final conclusions recorded.')}",
            "",
            "--------------------------------------------------------------------------------",
            " 6. INVESTIGATOR NOTES AUDIT",
            "--------------------------------------------------------------------------------"
        ])
        if notes:
            for n in notes:
                lines.append(f"   [{n.get('timestamp')}] {n.get('author')}: {n.get('note_text')}")
        else:
            lines.append("   (No investigator notes logged for this case.)")

        lines.extend([
            "",
            "--------------------------------------------------------------------------------",
            " 7. CASE ACTIVITY TIMELINE",
            "--------------------------------------------------------------------------------"
        ])
        for t in timeline:
            lines.append(f"   * {t.get('timestamp')} | {t.get('action_type')} by {t.get('actor')}: {t.get('description')}")

        lines.extend([
            "",
            "================================================================================",
            " DISCLAIMER: This document was generated by the AI-Powered UPI Fraud Detection   ",
            " Case Management System for educational and simulated SOC triage demonstrations. ",
            " It does not represent a confirmed criminal indictment or formal bank dispute.  ",
            "================================================================================"
        ])

        return "\n".join(lines)

    @classmethod
    def generate_pdf_report(
        cls,
        case: Dict[str, Any],
        notes: List[Dict[str, Any]],
        timeline: List[Dict[str, Any]]
    ) -> bytes:
        """
        Generate a styled, multi-page PDF case report using fpdf2.

        Args:
            case: Case dictionary from CaseDatabase.
            notes: List of note dictionaries.
            timeline: List of timeline dictionaries.

        Returns:
            bytes: Binary content of generated PDF document.
        """
        if not HAS_FPDF:
            # Fallback to plain text bytes if fpdf2 missing
            return cls.generate_text_report(case, notes, timeline).encode("utf-8")

        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        # Set default font
        pdf.set_font("Helvetica", "B", 16)
        pdf.set_text_color(17, 24, 39)  # Dark navy

        # Header Title
        pdf.cell(0, 10, text="FRAUD INVESTIGATION CASE DOSSIER", align="C", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(107, 114, 128)
        pdf.cell(0, 5, text="AI-Powered UPI Fraud Detection - SOC Incident Response Report", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)

        # Draw divider line
        pdf.set_draw_color(229, 231, 235)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(4)

        # 1. Case Metadata Box
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="1. CASE OVERVIEW & METADATA", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(55, 65, 81)

        def clean_pdf_text(text: str) -> str:
            if not text:
                return ""
            # Replace Rupee symbol and non-latin-1 characters
            t = str(text).replace("₹", "Rs. ")
            return t.encode("latin-1", "replace").decode("latin-1")

        col_w = 45
        val_w = 50

        def kv(key: str, val: str, end_row: bool = False):
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(col_w, 5, text=clean_pdf_text(key))
            pdf.set_font("Helvetica", "", 9)
            if end_row:
                pdf.cell(val_w, 5, text=clean_pdf_text(val), new_x="LMARGIN", new_y="NEXT")
            else:
                pdf.cell(val_w, 5, text=clean_pdf_text(val))

        # Row 1
        kv("Case ID:", str(case.get("case_id", "N/A")))
        kv("Transaction ID:", str(case.get("transaction_id", "N/A")), end_row=True)

        # Row 2
        kv("Current Status:", str(case.get("status", "Open")))
        kv("Priority Level:", str(case.get("priority", "Medium")), end_row=True)

        # Row 3
        kv("Lead Investigator:", str(case.get("assigned_investigator", "Unassigned")))
        kv("Created At:", str(case.get("created_at", "N/A")), end_row=True)

        # Row 4
        kv("Last Updated:", str(case.get("updated_at", "N/A")))
        kv("Resolution Date:", str(case.get("resolution_timestamp") or "In Progress"), end_row=True)

        pdf.ln(4)

        # 2. Transaction Telemetry
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="2. TRANSACTION TELEMETRY", new_x="LMARGIN", new_y="NEXT")

        kv("Transaction Amount:", f"INR {case.get('transaction_amount', 0.0):,.2f}")
        kv("Payment Rail:", str(case.get("transaction_type", "P2P")), end_row=True)

        kv("Beneficiary Name:", str(case.get("receiver_name", "Unknown")))
        kv("Beneficiary VPA:", str(case.get("receiver_upi_id", "unknown@upi")), end_row=True)

        pdf.ln(4)

        # 3. AI Risk Assessment & Explanations
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="3. AI FRAUD INTELLIGENCE & MODEL RISK", new_x="LMARGIN", new_y="NEXT")

        kv("Fraud Probability:", f"{case.get('fraud_probability', 0.0):.2%}")
        kv("Risk Category:", str(case.get("risk_category", "N/A")), end_row=True)

        kv("Composite Risk Score:", f"{case.get('risk_score', 0.0):.1f} / 100.0")
        kv("Decision Threshold:", "tau = 0.30", end_row=True)

        pdf.ln(2)
        pdf.set_font("Helvetica", "I", 8)
        exps = case.get("model_explanation", [])
        if exps:
            for exp in exps:
                pdf.cell(0, 4, text=clean_pdf_text(f"- {exp}"), new_x="LMARGIN", new_y="NEXT")

        pdf.ln(4)

        # 4. Behavioral Patterns
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="4. DETECTED BEHAVIORAL THREAT PATTERNS", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9)
        patterns = case.get("detected_patterns", [])
        if patterns:
            for p in patterns:
                pdf.cell(0, 5, text=clean_pdf_text(f"[!] {p}"), new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.cell(0, 5, text="[OK] No abnormal behavioral pattern flags detected.", new_x="LMARGIN", new_y="NEXT")

        pdf.ln(4)

        # 5. Defensive Recommendations
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="5. INVESTIGATION RECOMMENDATIONS", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 8)
        for rec in case.get("recommendations", []):
            pdf.multi_cell(0, 4, text=clean_pdf_text(f"-> {rec}"))
            pdf.ln(1)

        pdf.ln(4)

        # 6. Findings
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="6. FORMAL CASE FINDINGS", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 4.5, text=clean_pdf_text(str(case.get("findings", "Pending preliminary analysis."))))
        pdf.ln(4)

        # 7. Investigator Notes
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="7. INVESTIGATOR NOTES", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 8)
        if notes:
            for n in notes:
                pdf.multi_cell(0, 4, text=clean_pdf_text(f"[{n.get('timestamp')}] {n.get('author')}: {n.get('note_text')}"))
                pdf.ln(1)
        else:
            pdf.cell(0, 4, text="(No investigator notes recorded.)", new_x="LMARGIN", new_y="NEXT")

        pdf.ln(4)

        # 8. Activity Timeline
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 6, text="8. CASE AUDIT TIMELINE", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 8)
        for t in timeline:
            pdf.cell(0, 4, text=clean_pdf_text(f"- {t.get('timestamp')} | {t.get('action_type')} by {t.get('actor')}: {t.get('description')}"), new_x="LMARGIN", new_y="NEXT")

        pdf.ln(8)

        # Disclaimer
        pdf.set_font("Helvetica", "I", 7)
        pdf.set_text_color(156, 163, 175)
        pdf.multi_cell(
            0, 3.5,
            text="DISCLAIMER: This case report is generated by the AI-Powered UPI Fraud Detection system for educational and simulated SOC investigation purposes only. It does not constitute formal banking fraud verification or legal dispute documentation."
        )

        return bytes(pdf.output())
