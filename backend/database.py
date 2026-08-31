import sqlite3
from pathlib import Path
from typing import Optional
from backend.config import Config

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS reviews (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id VARCHAR(32) NOT NULL,
    review_status VARCHAR(16) NOT NULL CHECK(review_status IN ('ACCEPTED', 'EDITED', 'REJECTED')),
    reviewer_name VARCHAR(64) DEFAULT 'Network Operator',
    original_ai_diagnosis TEXT NOT NULL,
    final_diagnosis TEXT NOT NULL,
    reviewer_reason TEXT,
    applied_fix_verified BOOLEAN DEFAULT 0,
    verification_status VARCHAR(32) DEFAULT 'UNVERIFIED',
    verification_evidence TEXT,
    verification_result VARCHAR(16),
    observed_result TEXT,
    verified_fix TEXT,
    is_seed BOOLEAN DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS responsible_ai_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id VARCHAR(32) NOT NULL,
    review_id INTEGER,
    ai_fault_summary TEXT NOT NULL,
    human_correction TEXT NOT NULL,
    root_cause_of_ai_error TEXT NOT NULL,
    learning_note TEXT NOT NULL,
    verification_status VARCHAR(32) DEFAULT 'UNVERIFIED',
    is_seed BOOLEAN DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(review_id) REFERENCES reviews(review_id)
);

CREATE TABLE IF NOT EXISTS audit_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id VARCHAR(32) NOT NULL,
    review_id INTEGER,
    diagnosis_result TEXT,
    human_decision VARCHAR(16),
    reviewer_notes TEXT,
    is_seed BOOLEAN DEFAULT 0,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(review_id) REFERENCES reviews(review_id)
);
"""

def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Returns a SQLite connection configured with row_factory."""
    path = db_path or Config.DATABASE_PATH
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: Optional[str] = None):
    """Initializes SQLite database tables and executes migrations if needed."""
    conn = get_db_connection(db_path)
    try:
        with conn:
            conn.executescript(SCHEMA_SQL)
            
            # Migration check: Ensure new verification columns exist on existing databases
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(reviews)")
            existing_cols = {row["name"] for row in cursor.fetchall()}
            
            new_review_cols = [
                ("verification_status", "VARCHAR(32) DEFAULT 'UNVERIFIED'"),
                ("verification_evidence", "TEXT"),
                ("verification_result", "VARCHAR(16)"),
                ("observed_result", "TEXT"),
                ("verified_fix", "TEXT")
            ]
            for col_name, col_def in new_review_cols:
                if col_name not in existing_cols:
                    cursor.execute(f"ALTER TABLE reviews ADD COLUMN {col_name} {col_def}")

            cursor.execute("PRAGMA table_info(responsible_ai_log)")
            existing_log_cols = {row["name"] for row in cursor.fetchall()}
            if "verification_status" not in existing_log_cols:
                cursor.execute("ALTER TABLE responsible_ai_log ADD COLUMN verification_status VARCHAR(32) DEFAULT 'UNVERIFIED'")
    finally:
        conn.close()
