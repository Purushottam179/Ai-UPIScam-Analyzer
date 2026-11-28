"""
SQLite Persistence Layer for Fraud Investigation Cases.

Provides reliable, transactional storage for investigation cases, audit logs,
activity timelines, and investigator notes. Ensures cases persist across application restarts.
Enforces strict sanitization to never store credentials, PINs, or passwords.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple, Union
import os
import sqlite3
import json
import contextlib
from datetime import datetime

DEFAULT_DB_PATH = Path(
    os.environ.get(
        "UPI_DB_PATH",
        Path(__file__).resolve().parent.parent.parent / "data" / "cases.db"
    )
)

# Schema definition
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS cases (
    case_id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    status TEXT NOT NULL,
    priority TEXT NOT NULL,
    assigned_investigator TEXT,
    findings TEXT,
    resolution_timestamp TEXT,
    transaction_amount REAL NOT NULL,
    receiver_name TEXT NOT NULL,
    receiver_upi_id TEXT NOT NULL,
    transaction_type TEXT NOT NULL,
    fraud_probability REAL NOT NULL,
    risk_category TEXT NOT NULL,
    risk_score REAL NOT NULL,
    detected_patterns TEXT,
    model_explanation TEXT,
    shap_attribution TEXT,
    raw_telemetry TEXT,
    nlp_analysis TEXT,
    recommendations TEXT
);

CREATE TABLE IF NOT EXISTS case_timeline (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    action_type TEXT NOT NULL,
    actor TEXT NOT NULL,
    description TEXT NOT NULL,
    metadata TEXT,
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS case_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    author TEXT NOT NULL,
    note_text TEXT NOT NULL,
    FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_cases_tx_id ON cases(transaction_id);
CREATE INDEX IF NOT EXISTS idx_cases_status ON cases(status);
CREATE INDEX IF NOT EXISTS idx_cases_priority ON cases(priority);
CREATE INDEX IF NOT EXISTS idx_timeline_case_id ON case_timeline(case_id);
CREATE INDEX IF NOT EXISTS idx_notes_case_id ON case_notes(case_id);
"""

# Sensitive credential keys prohibited from persistent storage
PROHIBITED_CREDENTIAL_KEYS = {
    "pin", "upi_pin", "mpin", "otp", "password", "cvv", "card_number",
    "netbanking_password", "token", "secret"
}


def sanitize_payload(payload: Any) -> Any:
    """Recursively purge any accidental credential keys from telemetry dictionaries."""
    if isinstance(payload, dict):
        sanitized = {}
        for k, v in payload.items():
            if str(k).lower().strip() in PROHIBITED_CREDENTIAL_KEYS:
                continue
            sanitized[k] = sanitize_payload(v)
        return sanitized
    elif isinstance(payload, list):
        return [sanitize_payload(item) for item in payload]
    return payload


class CaseDatabase:
    """Reliable SQLite storage manager for investigation cases and audit trails."""

    def __init__(self, db_path: Union[str, Path] = DEFAULT_DB_PATH):
        """
        Initialize database connection manager and ensure schema creation.

        Args:
            db_path: Path to SQLite file or ':memory:' for tests.
        """
        self.db_path = str(db_path)
        self._shared_conn = None
        if self.db_path == ":memory:":
            self._shared_conn = sqlite3.connect(":memory:")
            self._shared_conn.row_factory = sqlite3.Row
            self._shared_conn.execute("PRAGMA foreign_keys = ON;")
        else:
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self._init_db()

    def close(self) -> None:
        """Close shared in-memory connection if open."""
        if self._shared_conn is not None:
            try:
                self._shared_conn.close()
            except Exception:
                pass
            self._shared_conn = None

    def __del__(self) -> None:
        """Destructor to ensure connection cleanup."""
        self.close()

    @contextlib.contextmanager
    def get_connection(self):
        """Create and configure a SQLite connection context manager with row factory."""
        if self._shared_conn is not None:
            yield self._shared_conn
            self._shared_conn.commit()
        else:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_db(self) -> None:
        """Execute DDL statements to set up schema and indexes."""
        with self.get_connection() as conn:
            conn.executescript(SCHEMA_SQL)

    def insert_case(self, case_record: Dict[str, Any]) -> str:
        """
        Insert a new investigation case into the database.

        Args:
            case_record: Dictionary containing all case parameters.

        Returns:
            str: The confirmed case_id.

        Raises:
            ValueError: If transaction_id already has an active case or required fields missing.
        """
        cid = case_record.get("case_id")
        txid = case_record.get("transaction_id")
        if not cid or not txid:
            raise ValueError("Case creation requires both 'case_id' and 'transaction_id'.")

        # Sanitize telemetry
        raw_telemetry = sanitize_payload(case_record.get("raw_telemetry", {}))

        with self.get_connection() as conn:
            # Check duplicate transaction ID
            cur = conn.cursor()
            cur.execute("SELECT case_id FROM cases WHERE transaction_id = ?", (txid,))
            existing = cur.fetchone()
            if existing:
                raise ValueError(
                    f"Duplicate prevented: Transaction '{txid}' is already registered under Case '{existing['case_id']}'."
                )

            sql = """
            INSERT INTO cases (
                case_id, transaction_id, created_at, updated_at, status, priority,
                assigned_investigator, findings, resolution_timestamp,
                transaction_amount, receiver_name, receiver_upi_id, transaction_type,
                fraud_probability, risk_category, risk_score, detected_patterns,
                model_explanation, shap_attribution, raw_telemetry, nlp_analysis,
                recommendations
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = (
                cid,
                txid,
                case_record.get("created_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                case_record.get("updated_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                case_record.get("status", "Open"),
                case_record.get("priority", "Medium"),
                case_record.get("assigned_investigator", "Unassigned"),
                case_record.get("findings", "Pending preliminary analysis."),
                case_record.get("resolution_timestamp"),
                float(case_record.get("transaction_amount", 0.0)),
                str(case_record.get("receiver_name", "Unknown")),
                str(case_record.get("receiver_upi_id", "unknown@upi")),
                str(case_record.get("transaction_type", "P2P")),
                float(case_record.get("fraud_probability", 0.0)),
                str(case_record.get("risk_category", "LOW RISK")),
                float(case_record.get("risk_score", 0.0)),
                json.dumps(case_record.get("detected_patterns", [])),
                json.dumps(case_record.get("model_explanation", [])),
                json.dumps(case_record.get("shap_attribution", {})),
                json.dumps(raw_telemetry),
                json.dumps(case_record.get("nlp_analysis")) if case_record.get("nlp_analysis") else None,
                json.dumps(case_record.get("recommendations", []))
            )
            cur.execute(sql, params)

            # Insert initial timeline record
            timeline_sql = """
            INSERT INTO case_timeline (case_id, timestamp, action_type, actor, description, metadata)
            VALUES (?, ?, ?, ?, ?, ?)
            """
            cur.execute(timeline_sql, (
                cid,
                case_record.get("created_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                "CREATED",
                case_record.get("assigned_investigator", "System"),
                f"Investigation case initiated for Transaction {txid} (Risk: {case_record.get('risk_category', 'UNKNOWN')}).",
                json.dumps({"priority": case_record.get("priority", "Medium"), "status": "Open"})
            ))

        return cid

    def get_case(self, case_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve full details of an individual case by ID."""
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,))
            row = cur.fetchone()
            if not row:
                return None
            return self._row_to_dict(row)

    def get_case_by_transaction_id(self, transaction_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve case associated with a specific transaction ID."""
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM cases WHERE transaction_id = ?", (transaction_id,))
            row = cur.fetchone()
            if not row:
                return None
            return self._row_to_dict(row)

    def list_cases(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        search_query: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        List cases with optional filtering and text search.

        Args:
            status: Filter by status ('Open', 'Under Investigation', 'Resolved', 'Closed').
            priority: Filter by priority ('Critical', 'High', 'Medium', 'Low').
            search_query: Search string across case_id, transaction_id, receiver_name, or VPA.

        Returns:
            List[Dict[str, Any]]: Filtered list of cases ordered latest first.
        """
        query = "SELECT * FROM cases WHERE 1=1"
        params = []

        if status and status.upper() != "ALL":
            query += " AND status = ?"
            params.append(status)

        if priority and priority.upper() != "ALL":
            query += " AND priority = ?"
            params.append(priority)

        if search_query:
            sq = f"%{search_query.strip()}%"
            query += " AND (case_id LIKE ? OR transaction_id LIKE ? OR receiver_name LIKE ? OR receiver_upi_id LIKE ?)"
            params.extend([sq, sq, sq, sq])

        query += " ORDER BY created_at DESC"

        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute(query, params)
            rows = cur.fetchall()
            return [self._row_to_dict(r) for r in rows]

    def update_status(
        self,
        case_id: str,
        new_status: str,
        actor: str = "Analyst",
        notes: Optional[str] = None
    ) -> bool:
        """
        Update the status of an existing case and append a timeline event.

        Args:
            case_id: Target case ID.
            new_status: New status ('Open', 'Under Investigation', 'Resolved', 'Closed').
            actor: Person or service making the change.
            notes: Optional explanatory notes.

        Returns:
            bool: True if updated, False if case not found.
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        res_time = now if new_status in ("Resolved", "Closed") else None

        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT status FROM cases WHERE case_id = ?", (case_id,))
            row = cur.fetchone()
            if not row:
                return False

            old_status = row["status"]
            if old_status == new_status:
                return True  # No change required

            cur.execute("""
                UPDATE cases
                SET status = ?, updated_at = ?, resolution_timestamp = COALESCE(?, resolution_timestamp)
                WHERE case_id = ?
            """, (new_status, now, res_time, case_id))

            desc = f"Status updated from '{old_status}' to '{new_status}'."
            if notes:
                desc += f" Remarks: {notes}"

            cur.execute("""
                INSERT INTO case_timeline (case_id, timestamp, action_type, actor, description, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (case_id, now, "STATUS_CHANGE", actor, desc, json.dumps({"from": old_status, "to": new_status})))

            return True

    def update_priority(self, case_id: str, new_priority: str, actor: str = "Analyst") -> bool:
        """Update case investigation priority and log to timeline."""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT priority FROM cases WHERE case_id = ?", (case_id,))
            row = cur.fetchone()
            if not row:
                return False

            old_priority = row["priority"]
            if old_priority == new_priority:
                return True

            cur.execute("UPDATE cases SET priority = ?, updated_at = ? WHERE case_id = ?", (new_priority, now, case_id))
            cur.execute("""
                INSERT INTO case_timeline (case_id, timestamp, action_type, actor, description, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (case_id, now, "PRIORITY_CHANGE", actor, f"Priority adjusted from '{old_priority}' to '{new_priority}'.",
                  json.dumps({"from": old_priority, "to": new_priority})))
            return True

    def update_findings(self, case_id: str, findings: str, actor: str = "Analyst") -> bool:
        """Record forensic investigation findings."""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("UPDATE cases SET findings = ?, updated_at = ? WHERE case_id = ?", (findings, now, case_id))
            if cur.rowcount == 0:
                return False

            cur.execute("""
                INSERT INTO case_timeline (case_id, timestamp, action_type, actor, description, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (case_id, now, "FINDINGS_UPDATED", actor, "Case findings and conclusions updated.", None))
            return True

    def add_note(self, case_id: str, note_text: str, author: str = "Analyst") -> Dict[str, Any]:
        """Add an analyst note and log to timeline."""
        text = str(note_text).strip()
        if not text:
            raise ValueError("Note text cannot be empty.")

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO case_notes (case_id, timestamp, author, note_text)
                VALUES (?, ?, ?, ?)
            """, (case_id, now, author, text))
            note_id = cur.lastrowid

            cur.execute("UPDATE cases SET updated_at = ? WHERE case_id = ?", (now, case_id))

            cur.execute("""
                INSERT INTO case_timeline (case_id, timestamp, action_type, actor, description, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (case_id, now, "NOTE_ADDED", author, f"Analyst note logged: {text[:60]}...", None))

            return {
                "id": note_id,
                "case_id": case_id,
                "timestamp": now,
                "author": author,
                "note_text": text
            }

    def get_notes(self, case_id: str) -> List[Dict[str, Any]]:
        """Retrieve all notes for a specific case."""
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM case_notes WHERE case_id = ? ORDER BY timestamp ASC", (case_id,))
            return [dict(r) for r in cur.fetchall()]

    def get_timeline(self, case_id: str) -> List[Dict[str, Any]]:
        """Retrieve audit timeline for a specific case."""
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM case_timeline WHERE case_id = ? ORDER BY timestamp ASC", (case_id,))
            return [dict(r) for r in cur.fetchall()]

    def get_case_counts(self) -> Dict[str, int]:
        """Get aggregate counts across all cases."""
        with self.get_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT status, priority FROM cases")
            rows = cur.fetchall()

            total = len(rows)
            open_cases = sum(1 for r in rows if r["status"] == "Open")
            under_inv = sum(1 for r in rows if r["status"] == "Under Investigation")
            resolved = sum(1 for r in rows if r["status"] == "Resolved")
            closed = sum(1 for r in rows if r["status"] == "Closed")
            high_priority = sum(1 for r in rows if r["priority"] in ("Critical", "High"))

            return {
                "total": total,
                "open": open_cases,
                "under_investigation": under_inv,
                "resolved": resolved,
                "closed": closed,
                "high_priority": high_priority
            }

    def _row_to_dict(self, row: sqlite3.Row) -> Dict[str, Any]:
        """Convert a database row into a structured dictionary with deserialized JSON."""
        d = dict(row)
        for json_col in ["detected_patterns", "model_explanation", "shap_attribution", "raw_telemetry", "nlp_analysis", "recommendations"]:
            val = d.get(json_col)
            if val is not None and isinstance(val, str):
                try:
                    d[json_col] = json.loads(val)
                except Exception:
                    pass
        return d
