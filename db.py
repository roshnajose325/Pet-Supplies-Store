"""
Database abstraction layer supporting both SQLite (zero-setup local dev &
ephemeral fallback) and PostgreSQL (persistent production DB on Vercel via
DATABASE_URL, e.g., Neon or Supabase).
"""

import os
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = (os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or "").strip()

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://") :]

IS_POSTGRES = DATABASE_URL.startswith("postgresql://")

if IS_POSTGRES:
    import psycopg
    from psycopg.rows import dict_row


def get_sqlite_path() -> str:
    """Use /tmp on Vercel serverless read-only filesystems; repo root locally."""
    if os.getenv("VERCEL"):
        return "/tmp/paws_and_clover.db"
    return str(BASE_DIR / "petstore.db")


class DBConnection:
    """Thin context-managed wrapper with uniform `?` parameter placeholders."""

    def __init__(self) -> None:
        self.is_pg = IS_POSTGRES
        if self.is_pg:
            self.conn = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        else:
            self.conn = sqlite3.connect(get_sqlite_path(), timeout=15)
            self.conn.row_factory = sqlite3.Row
            self.conn.execute("PRAGMA foreign_keys = ON;")

    def _sql(self, query: str) -> str:
        return query.replace("?", "%s") if self.is_pg else query

    def execute(self, query: str, params: Iterable[Any] = ()) -> Any:
        sql = self._sql(query)
        cur = self.conn.cursor()
        cur.execute(sql, tuple(params))
        return cur

    def insert_returning_id(self, query: str, params: Iterable[Any] = ()) -> int:
        """Execute an INSERT statement and return the newly created primary key."""
        if self.is_pg:
            cur = self.execute(f"{query.rstrip().rstrip(';')} RETURNING id", params)
            row = cur.fetchone()
            return int(row["id"])
        cur = self.execute(query, params)
        return int(cur.lastrowid)

    def fetchone(self, query: str, params: Iterable[Any] = ()) -> Optional[dict]:
        cur = self.execute(query, params)
        row = cur.fetchone()
        return dict(row) if row is not None else None

    def fetchall(self, query: str, params: Iterable[Any] = ()) -> list[dict]:
        cur = self.execute(query, params)
        rows = cur.fetchall()
        return [dict(r) for r in rows]

    def commit(self) -> None:
        self.conn.commit()

    def rollback(self) -> None:
        self.conn.rollback()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "DBConnection":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()
        self.close()


def get_dialect() -> str:
    return "postgresql" if IS_POSTGRES else "sqlite"
