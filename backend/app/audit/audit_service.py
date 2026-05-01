from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.config import DB_PATH


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class AuditService:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path

    def init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    details_json TEXT NOT NULL
                )
                """
            )

    def log(self, document_id: str, event_type: str, details: dict[str, Any], actor: str = "local-user") -> None:
        safe_details = dict(details)
        safe_details.pop("full_text", None)
        with sqlite3.connect(self.db_path) as con:
            con.execute(
                "INSERT INTO audit_log(document_id, event_type, actor, created_at, details_json) VALUES (?, ?, ?, ?, ?)",
                (document_id, event_type, actor, now_iso(), json.dumps(safe_details, ensure_ascii=False)),
            )

    def list_for_document(self, document_id: str) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as con:
            rows = con.execute(
                "SELECT id, event_type, actor, created_at, details_json FROM audit_log WHERE document_id=? ORDER BY id",
                (document_id,),
            ).fetchall()
        return [
            {
                "id": row[0],
                "event_type": row[1],
                "actor": row[2],
                "created_at": row[3],
                "details": json.loads(row[4]),
            }
            for row in rows
        ]
