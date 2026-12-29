"""Persistent, approval-aware task lifecycle for NEXORA.

This module tracks work; it does not execute shell commands or access external apps.
Execution adapters must be separately permissioned and must verify their outcomes.
Compatible with Python 3.10+ and the standard library only.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATUSES = {"awaiting_approval", "queued", "running", "succeeded", "failed", "cancelled"}
TERMINAL = {"succeeded", "failed", "cancelled"}


class TaskStateError(ValueError):
    """Raised when a task transition is not allowed."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TaskStore:
    """SQLite-backed task tracker with explicit approval gates.

    A task marked approval_required cannot be started until approve() is called.
    The store intentionally does not run commands; a trusted adapter does that.
    """

    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    approval_required INTEGER NOT NULL,
                    approved_at TEXT,
                    payload_json TEXT NOT NULL,
                    result_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status_created ON tasks(status, created_at)")

    @staticmethod
    def _decode(row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        item = dict(row)
        item["approval_required"] = bool(item["approval_required"])
        item["payload"] = json.loads(item.pop("payload_json"))
        raw_result = item.pop("result_json")
        item["result"] = json.loads(raw_result) if raw_result else None
        return item

    def create(
        self,
        title: str,
        agent_id: str,
        payload: dict[str, Any] | None = None,
        *,
        approval_required: bool = True,
    ) -> dict[str, Any]:
        title = title.strip()
        agent_id = agent_id.strip().lower()
        if not title:
            raise ValueError("Task title is required.")
        if not agent_id:
            raise ValueError("Agent ID is required.")
        if payload is not None and not isinstance(payload, dict):
            raise TypeError("Task payload must be a JSON object.")
        payload_json = json.dumps(payload or {}, ensure_ascii=False)
        task_id = str(uuid.uuid4())
        now = _now()
        status = "awaiting_approval" if approval_required else "queued"
        with self._connect() as conn:
            conn.execute(
                """INSERT INTO tasks
                (task_id,title,agent_id,status,approval_required,payload_json,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?)""",
                (task_id, title, agent_id, status, int(approval_required), payload_json, now, now),
            )
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return self._decode(row)  # type: ignore[return-value]

    def get(self, task_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return self._decode(row)

    def list(self, *, status: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
        if status is not None and status not in STATUSES:
            raise ValueError(f"Unknown task status: {status}")
        limit = max(1, min(int(limit), 500))
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM tasks WHERE status=? ORDER BY created_at DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
        return [self._decode(row) for row in rows]  # type: ignore[misc]

    def _transition(
        self,
        task_id: str,
        expected: set[str],
        target: str,
        *,
        result: dict[str, Any] | None = None,
        error: str | None = None,
        approve: bool = False,
    ) -> dict[str, Any]:
        if target not in STATUSES:
            raise ValueError(f"Unknown target status: {target}")
        now = _now()
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
            if row is None:
                raise KeyError(f"Task not found: {task_id}")
            current = row["status"]
            if current not in expected:
                raise TaskStateError(f"Cannot move task from {current} to {target}.")
            if target == "running" and row["approval_required"] and not row["approved_at"]:
                raise TaskStateError("Explicit approval is required before this task can run.")
            conn.execute(
                """UPDATE tasks SET status=?, updated_at=?,
                   approved_at=CASE WHEN ? THEN ? ELSE approved_at END,
                   result_json=?, error=? WHERE task_id=?""",
                (
                    target, now, int(approve), now,
                    json.dumps(result, ensure_ascii=False) if result is not None else None,
                    error, task_id,
                ),
            )
            updated = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
        return self._decode(updated)  # type: ignore[return-value]

    def approve(self, task_id: str) -> dict[str, Any]:
        return self._transition(task_id, {"awaiting_approval"}, "queued", approve=True)

    def start(self, task_id: str) -> dict[str, Any]:
        return self._transition(task_id, {"queued"}, "running")

    def complete(self, task_id: str, verified_result: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(verified_result, dict) or not verified_result.get("verified"):
            raise ValueError("A verified result object is required before marking a task successful.")
        return self._transition(task_id, {"running"}, "succeeded", result=verified_result)

    def fail(self, task_id: str, reason: str) -> dict[str, Any]:
        reason = reason.strip()
        if not reason:
            raise ValueError("Failure reason is required.")
        return self._transition(task_id, {"running"}, "failed", error=reason)

    def cancel(self, task_id: str) -> dict[str, Any]:
        return self._transition(
            task_id,
            {"awaiting_approval", "queued", "running"},
            "cancelled",
        )
