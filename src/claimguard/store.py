"""SQLite storage for audits, findings and the review queue.

Why this file exists: an audit is only useful if it can be found
again. This module is the only place that touches the database, so
the API and CLI never write SQL by hand. Every operation opens its
own short-lived connection.
"""

from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path

from .schemas import AuditResult, ReviewDecision


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Open a connection and create the tables when they are missing."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS audits (
            audit_id TEXT PRIMARY KEY,
            claim_id TEXT NOT NULL,
            policy_id TEXT NOT NULL,
            verdict TEXT NOT NULL,
            review_status TEXT NOT NULL DEFAULT 'pending',
            review_note TEXT,
            payload TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS audit_trail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_id TEXT NOT NULL,
            action TEXT NOT NULL,
            actor TEXT NOT NULL DEFAULT 'system',
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        )"""
    )
    conn.commit()
    return conn


def new_audit_id() -> str:
    """Make a fresh audit id."""
    return f"AUD-{uuid.uuid4().hex[:8].upper()}"


def save_audit(db_path: str | Path, result: AuditResult) -> AuditResult:
    """Save an audit result and record its creation in the trail."""
    conn = connect(db_path)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO audits (audit_id, claim_id, policy_id, verdict,"
            " review_status, review_note, payload) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                result.audit_id,
                result.claim_id,
                result.policy_id,
                result.verdict.value,
                result.review_status,
                result.review_note,
                result.model_dump_json(),
            ),
        )
        conn.execute(
            "INSERT INTO audit_trail (audit_id, action, actor, note) VALUES (?, ?, ?, ?)",
            (result.audit_id, "created", "system", result.verdict.value),
        )
        conn.commit()
    finally:
        conn.close()
    return result


def get_audit(db_path: str | Path, audit_id: str) -> AuditResult | None:
    """Return one saved audit, or None when the id is unknown."""
    conn = connect(db_path)
    try:
        row = conn.execute("SELECT payload FROM audits WHERE audit_id = ?", (audit_id,)).fetchone()
    finally:
        conn.close()
    return AuditResult.model_validate_json(row["payload"]) if row else None


def list_audits(db_path: str | Path) -> list[AuditResult]:
    """Return all saved audits, newest first."""
    conn = connect(db_path)
    try:
        rows = conn.execute("SELECT payload FROM audits ORDER BY created_at DESC").fetchall()
    finally:
        conn.close()
    return [AuditResult.model_validate_json(r["payload"]) for r in rows]


def list_review_queue(db_path: str | Path) -> list[AuditResult]:
    """Return audits still waiting for a human decision."""
    return [a for a in list_audits(db_path) if a.review_status == "pending"]


def review_audit(db_path: str | Path, audit_id: str, decision: ReviewDecision) -> AuditResult | None:
    """Record a human approve or reject. A decided audit cannot be re-decided."""
    existing = get_audit(db_path, audit_id)
    if existing is None:
        return None
    if existing.review_status != "pending":
        raise ValueError(f"Audit {audit_id} was already {existing.review_status}.")
    existing.review_status = "approved" if decision.decision == "approve" else "rejected"
    existing.review_note = decision.note
    conn = connect(db_path)
    try:
        conn.execute(
            "UPDATE audits SET review_status = ?, review_note = ?, payload = ? WHERE audit_id = ?",
            (existing.review_status, decision.note, existing.model_dump_json(), audit_id),
        )
        conn.execute(
            "INSERT INTO audit_trail (audit_id, action, actor, note) VALUES (?, ?, ?, ?)",
            (audit_id, decision.decision, decision.reviewer, decision.note),
        )
        conn.commit()
    finally:
        conn.close()
    return existing


def trail(db_path: str | Path, audit_id: str) -> list[dict[str, object]]:
    """Return the audit trail entries for one audit, oldest first."""
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT action, actor, note, created_at FROM audit_trail WHERE audit_id = ? ORDER BY id",
            (audit_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def counts(db_path: str | Path) -> dict[str, object]:
    """Return simple counts for the metrics endpoint."""
    audits = list_audits(db_path)
    return {
        "total_audits": len(audits),
        "pending_review": sum(1 for a in audits if a.review_status == "pending"),
        "by_verdict": {v: sum(1 for a in audits if a.verdict.value == v) for v in {a.verdict.value for a in audits}},
        "total_findings": sum(len(a.findings) for a in audits),
    }
