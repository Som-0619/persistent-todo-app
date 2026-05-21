"""SQLite persistence for todos."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "todos.db"

VALID_STATUSES = frozenset({"pending", "done"})
VALID_PRIORITIES = frozenset({"low", "medium", "high"})


@dataclass(frozen=True)
class Todo:
    id: int
    title: str
    description: str
    status: str
    priority: str
    created_at: str
    updated_at: str


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcards so literal % and _ in user input match correctly."""
    return (
        term.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'done')),
                priority TEXT NOT NULL DEFAULT 'medium'
                    CHECK (priority IN ('low', 'medium', 'high')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_todos_status ON todos(status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_todos_priority ON todos(priority)"
        )


def _row_to_todo(row: sqlite3.Row) -> Todo:
    return Todo(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        status=row["status"],
        priority=row["priority"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def create_todo(
    title: str,
    description: str = "",
    priority: str = "medium",
    db_path: Path = DEFAULT_DB_PATH,
) -> Todo:
    title = title.strip()
    if not title:
        raise ValueError("Title cannot be empty.")
    priority = priority.lower()
    if priority not in VALID_PRIORITIES:
        raise ValueError(f"Priority must be one of: {', '.join(sorted(VALID_PRIORITIES))}")

    now = _utc_now()
    with _connect(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO todos (title, description, status, priority, created_at, updated_at)
            VALUES (?, ?, 'pending', ?, ?, ?)
            """,
            (title, description.strip(), priority, now, now),
        )
        todo_id = cursor.lastrowid
        row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    return _row_to_todo(row)


def get_todo(todo_id: int, db_path: Path = DEFAULT_DB_PATH) -> Todo | None:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    return _row_to_todo(row) if row else None


def list_todos(
    *,
    status: str | None = None,
    priority: str | None = None,
    search: str | None = None,
    sort: str = "updated",
    db_path: Path = DEFAULT_DB_PATH,
) -> list[Todo]:
    if status is not None:
        status = status.lower()
        if status not in VALID_STATUSES:
            raise ValueError(f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}")
    if priority is not None:
        priority = priority.lower()
        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Priority must be one of: {', '.join(sorted(VALID_PRIORITIES))}")

    clauses: list[str] = []
    params: list[str] = []

    if status:
        clauses.append("status = ?")
        params.append(status)
    if priority:
        clauses.append("priority = ?")
        params.append(priority)
    if search:
        escaped = _escape_like(search.strip())
        term = f"%{escaped}%"
        clauses.append(
            "(title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\')"
        )
        params.extend([term, term])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    order_map = {
        "updated": "updated_at DESC",
        "created": "created_at DESC",
        "priority": """
            CASE priority
                WHEN 'high' THEN 0
                WHEN 'medium' THEN 1
                WHEN 'low' THEN 2
            END,
            updated_at DESC
        """,
        "title": "title COLLATE NOCASE ASC",
    }
    if sort not in order_map:
        raise ValueError(f"Sort must be one of: {', '.join(sorted(order_map))}")
    order_by = order_map[sort]

    query = f"SELECT * FROM todos {where} ORDER BY {order_by}"

    with _connect(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_todo(r) for r in rows]


def update_todo(
    todo_id: int,
    *,
    title: str | None = None,
    description: str | None = None,
    status: str | None = None,
    priority: str | None = None,
    db_path: Path = DEFAULT_DB_PATH,
) -> Todo:
    existing = get_todo(todo_id, db_path)
    if not existing:
        raise LookupError(f"Todo #{todo_id} not found.")

    new_title = existing.title if title is None else title.strip()
    if not new_title:
        raise ValueError("Title cannot be empty.")

    new_description = existing.description if description is None else description.strip()

    new_status = existing.status if status is None else status.lower()
    if new_status not in VALID_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(sorted(VALID_STATUSES))}")

    new_priority = existing.priority if priority is None else priority.lower()
    if new_priority not in VALID_PRIORITIES:
        raise ValueError(f"Priority must be one of: {', '.join(sorted(VALID_PRIORITIES))}")

    now = _utc_now()
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE todos
            SET title = ?, description = ?, status = ?, priority = ?, updated_at = ?
            WHERE id = ?
            """,
            (new_title, new_description, new_status, new_priority, now, todo_id),
        )
        row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    return _row_to_todo(row)


def delete_todo(todo_id: int, db_path: Path = DEFAULT_DB_PATH) -> bool:
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    return cursor.rowcount > 0


def delete_all_done(db_path: Path = DEFAULT_DB_PATH) -> int:
    """Bulk-clear completed todos (convenience beyond single delete)."""
    with _connect(db_path) as conn:
        cursor = conn.execute("DELETE FROM todos WHERE status = 'done'")
    return cursor.rowcount


def format_todo(todo: Todo) -> str:
    status_mark = "✓" if todo.status == "done" else "○"
    desc = f"\n    {todo.description}" if todo.description else ""
    return (
        f"[{todo.id}] {status_mark} {todo.title} ({todo.priority}, {todo.status})"
        f"{desc}\n    updated: {todo.updated_at}"
    )


def format_todos(todos: Iterable[Todo]) -> str:
    items = list(todos)
    if not items:
        return "No todos found."
    return "\n".join(format_todo(t) for t in items)
