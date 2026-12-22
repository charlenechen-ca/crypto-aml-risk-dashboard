"""Append-only application audit records persisted in local SQLite."""

import json
import os
import sqlite3
from pathlib import Path

from src.models import utc_now_iso


DECISIONS = (
    "No candidate — close review",
    "Dismiss candidate — documented mismatch",
    "Escalate — corroboration required",
    "Second review required",
)


def database_path():
    return Path(os.getenv("KYB_AUDIT_DB", ".cache/kyb_audit.db"))


def _connect():
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=10)
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS review_audit (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            subject_name TEXT NOT NULL,
            subject_id TEXT NOT NULL,
            decision TEXT NOT NULL,
            rationale TEXT NOT NULL,
            evidence_json TEXT NOT NULL
        )
        """
    )
    return connection


def record_decision(subject_name, subject_id, decision, rationale, evidence):
    if decision not in DECISIONS:
        raise ValueError("Select a supported review decision.")
    cleaned = " ".join(rationale.split())
    if len(cleaned) < 20:
        raise ValueError("Provide a corroboration rationale of at least 20 characters.")
    if len(cleaned) > 2000:
        raise ValueError("Keep the review rationale under 2,000 characters.")
    if not subject_name.strip():
        raise ValueError("A subject name is required.")
    serialized = json.dumps(evidence, ensure_ascii=False, sort_keys=True)
    with _connect() as connection:
        cursor = connection.execute(
            """
            INSERT INTO review_audit
            (created_at, subject_name, subject_id, decision, rationale, evidence_json)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (utc_now_iso(), subject_name.strip(), subject_id.strip(), decision, cleaned, serialized),
        )
        return cursor.lastrowid


def list_decisions(limit=100):
    with _connect() as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT id, created_at, subject_name, subject_id, decision, rationale, evidence_json
            FROM review_audit ORDER BY id DESC LIMIT ?
            """,
            (max(1, min(int(limit), 500)),),
        ).fetchall()
    return [dict(row) for row in rows]
