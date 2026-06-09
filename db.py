from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

DB_DIR = Path(__file__).resolve().parent / "data"
DB_PATH = DB_DIR / "app.db"


@dataclass
class Pagination:
    limit: int = 50
    offset: int = 0


def _row_factory(cursor: sqlite3.Cursor, row: tuple[Any, ...]) -> dict[str, Any]:
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


def _to_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True)


def _from_json(value: str | None, fallback: Any) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return fallback


@contextmanager
def get_conn() -> Iterable[sqlite3.Connection]:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = _row_factory
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table});").fetchall()
    return {str(r["name"]) for r in rows}


def _needs_schema_reset(conn: sqlite3.Connection) -> bool:
    cols = _table_columns(conn, "courses")
    if not cols:
        return False
    if "description" not in cols:
        return True
    topic_cols = _table_columns(conn, "topics")
    if "title" in topic_cols and "name" not in topic_cols:
        return True
    mat_cols = _table_columns(conn, "materials")
    if mat_cols and "file_name" not in mat_cols:
        return True
    return False


def _maybe_reset_legacy_schema() -> None:
    if not DB_PATH.exists():
        return
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = _row_factory
    try:
        if _needs_schema_reset(conn):
            backup = DB_PATH.with_suffix(".db.bak")
            if backup.exists():
                backup.unlink()
            DB_PATH.rename(backup)
    finally:
        conn.close()


def init_db() -> None:
    _maybe_reset_legacy_schema()
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                difficulty_base INTEGER NOT NULL DEFAULT 2,
                UNIQUE(course_id, name),
                FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS subtopics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                keywords TEXT NOT NULL DEFAULT '[]',
                UNIQUE(topic_id, name),
                FOREIGN KEY(topic_id) REFERENCES topics(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS materials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER,
                file_name TEXT NOT NULL,
                stored_path TEXT NOT NULL UNIQUE,
                file_type TEXT NOT NULL,
                size_bytes INTEGER NOT NULL DEFAULT 0,
                text_excerpt TEXT NOT NULL DEFAULT '',
                extracted_text TEXT NOT NULL DEFAULT '',
                topics_json TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                topic_id INTEGER,
                subtopic_id INTEGER,
                difficulty INTEGER NOT NULL DEFAULT 2,
                task_type TEXT NOT NULL DEFAULT 'practice',
                prompt TEXT NOT NULL,
                expected_answer TEXT NOT NULL DEFAULT '',
                rubric TEXT NOT NULL DEFAULT '',
                metadata_json TEXT NOT NULL DEFAULT '{}',
                source TEXT NOT NULL DEFAULT 'generated',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES topics(id) ON DELETE SET NULL,
                FOREIGN KEY(subtopic_id) REFERENCES subtopics(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id INTEGER NOT NULL,
                user_answer TEXT NOT NULL,
                score REAL NOT NULL,
                feedback TEXT NOT NULL DEFAULT '',
                time_spent_sec INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS mistakes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                course_id INTEGER NOT NULL,
                topic_id INTEGER,
                subtopic_id INTEGER,
                description TEXT NOT NULL,
                severity INTEGER NOT NULL DEFAULT 1,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE,
                FOREIGN KEY(topic_id) REFERENCES topics(id) ON DELETE SET NULL,
                FOREIGN KEY(subtopic_id) REFERENCES subtopics(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT ''
            );
            """
        )


def reset_db() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    init_db()


def fetch_all_courses() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, description, created_at FROM courses ORDER BY name ASC;"
        ).fetchall()
    return rows


def create_course(name: str, description: str = "") -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO courses(name, description) VALUES(?, ?);", (name, description)
        )
        row = conn.execute(
            "SELECT id, name, description, created_at FROM courses WHERE id = ?;",
            (cur.lastrowid,),
        ).fetchone()
    return row


def get_course(course_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, description, created_at FROM courses WHERE id = ?;",
            (course_id,),
        ).fetchone()
    return row


def create_topic(course_id: int, name: str, difficulty_base: int = 2) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO topics(course_id, name, difficulty_base)
            VALUES(?, ?, ?);
            """,
            (course_id, name, difficulty_base),
        )
        row = conn.execute(
            "SELECT * FROM topics WHERE id = ?;", (cur.lastrowid,)
        ).fetchone()
    return row


def list_topics(course_id: int | None = None) -> list[dict[str, Any]]:
    query = "SELECT * FROM topics"
    args: tuple[Any, ...] = ()
    if course_id is not None:
        query += " WHERE course_id = ?"
        args = (course_id,)
    query += " ORDER BY name ASC;"
    with get_conn() as conn:
        rows = conn.execute(query, args).fetchall()
    return rows


def create_subtopic(topic_id: int, name: str, keywords: list[str] | None = None) -> dict[str, Any]:
    payload = keywords or []
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO subtopics(topic_id, name, keywords) VALUES(?, ?, ?);",
            (topic_id, name, _to_json(payload)),
        )
        row = conn.execute("SELECT * FROM subtopics WHERE id = ?;", (cur.lastrowid,)).fetchone()
    row["keywords"] = _from_json(row.get("keywords"), [])
    return row


def list_subtopics(topic_id: int | None = None, course_id: int | None = None) -> list[dict[str, Any]]:
    if topic_id is not None:
        query = "SELECT * FROM subtopics WHERE topic_id = ? ORDER BY name ASC;"
        args: tuple[Any, ...] = (topic_id,)
    elif course_id is not None:
        query = """
            SELECT s.* FROM subtopics s
            JOIN topics t ON t.id = s.topic_id
            WHERE t.course_id = ?
            ORDER BY s.name ASC;
        """
        args = (course_id,)
    else:
        query = "SELECT * FROM subtopics ORDER BY name ASC;"
        args = ()
    with get_conn() as conn:
        rows = conn.execute(query, args).fetchall()
    for row in rows:
        row["keywords"] = _from_json(row.get("keywords"), [])
    return rows


def create_material(
    file_name: str,
    stored_path: str,
    file_type: str,
    size_bytes: int,
    extracted_text: str,
    text_excerpt: str,
    topics: list[str],
    course_id: int | None = None,
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO materials(
                course_id, file_name, stored_path, file_type, size_bytes,
                text_excerpt, extracted_text, topics_json
            )
            VALUES(?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                course_id,
                file_name,
                stored_path,
                file_type,
                size_bytes,
                text_excerpt,
                extracted_text,
                _to_json(topics),
            ),
        )
        row = conn.execute("SELECT * FROM materials WHERE id = ?;", (cur.lastrowid,)).fetchone()
    row["topics"] = _from_json(row.pop("topics_json", "[]"), [])
    return row


def list_materials(course_id: int | None = None) -> list[dict[str, Any]]:
    query = "SELECT * FROM materials"
    args: tuple[Any, ...] = ()
    if course_id is not None:
        query += " WHERE course_id = ?"
        args = (course_id,)
    query += " ORDER BY created_at DESC;"
    with get_conn() as conn:
        rows = conn.execute(query, args).fetchall()
    for row in rows:
        row["topics"] = _from_json(row.pop("topics_json", "[]"), [])
    return rows


def create_task(
    course_id: int,
    prompt: str,
    expected_answer: str = "",
    rubric: str = "",
    difficulty: int = 2,
    task_type: str = "practice",
    topic_id: int | None = None,
    subtopic_id: int | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO tasks(
                course_id, topic_id, subtopic_id, difficulty, task_type,
                prompt, expected_answer, rubric, metadata_json
            )
            VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                course_id,
                topic_id,
                subtopic_id,
                difficulty,
                task_type,
                prompt,
                expected_answer,
                rubric,
                _to_json(metadata or {}),
            ),
        )
        row = conn.execute("SELECT * FROM tasks WHERE id = ?;", (cur.lastrowid,)).fetchone()
    row["metadata"] = _from_json(row.pop("metadata_json", "{}"), {})
    return row


def list_tasks(
    course_id: int | None = None,
    topic_id: int | None = None,
    subtopic_id: int | None = None,
    page: Pagination | None = None,
) -> list[dict[str, Any]]:
    page = page or Pagination()
    query = "SELECT * FROM tasks WHERE 1=1"
    args: list[Any] = []
    if course_id is not None:
        query += " AND course_id = ?"
        args.append(course_id)
    if topic_id is not None:
        query += " AND topic_id = ?"
        args.append(topic_id)
    if subtopic_id is not None:
        query += " AND subtopic_id = ?"
        args.append(subtopic_id)
    query += " ORDER BY created_at DESC LIMIT ? OFFSET ?;"
    args.extend([page.limit, page.offset])
    with get_conn() as conn:
        rows = conn.execute(query, tuple(args)).fetchall()
    for row in rows:
        row["metadata"] = _from_json(row.pop("metadata_json", "{}"), {})
    return rows


def get_task(task_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?;", (task_id,)).fetchone()
    if row:
        row["metadata"] = _from_json(row.pop("metadata_json", "{}"), {})
    return row


def create_attempt(
    task_id: int,
    user_answer: str,
    score: float,
    feedback: str,
    time_spent_sec: int = 0,
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO attempts(task_id, user_answer, score, feedback, time_spent_sec)
            VALUES(?, ?, ?, ?, ?);
            """,
            (task_id, user_answer, score, feedback, time_spent_sec),
        )
        row = conn.execute("SELECT * FROM attempts WHERE id = ?;", (cur.lastrowid,)).fetchone()
    return row


def list_attempts(task_id: int | None = None, course_id: int | None = None) -> list[dict[str, Any]]:
    if task_id is not None:
        query = "SELECT * FROM attempts WHERE task_id = ? ORDER BY created_at DESC;"
        args: tuple[Any, ...] = (task_id,)
    elif course_id is not None:
        query = """
            SELECT a.* FROM attempts a
            JOIN tasks t ON t.id = a.task_id
            WHERE t.course_id = ?
            ORDER BY a.created_at DESC;
        """
        args = (course_id,)
    else:
        query = "SELECT * FROM attempts ORDER BY created_at DESC;"
        args = ()
    with get_conn() as conn:
        rows = conn.execute(query, args).fetchall()
    return rows


def create_mistake(
    course_id: int,
    description: str,
    severity: int = 1,
    topic_id: int | None = None,
    subtopic_id: int | None = None,
    resolved: bool = False,
) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO mistakes(course_id, topic_id, subtopic_id, description, severity, resolved)
            VALUES(?, ?, ?, ?, ?, ?);
            """,
            (course_id, topic_id, subtopic_id, description, severity, int(resolved)),
        )
        row = conn.execute("SELECT * FROM mistakes WHERE id = ?;", (cur.lastrowid,)).fetchone()
    row["resolved"] = bool(row["resolved"])
    return row


def list_mistakes(course_id: int | None = None, unresolved_only: bool = False) -> list[dict[str, Any]]:
    query = "SELECT * FROM mistakes WHERE 1=1"
    args: list[Any] = []
    if course_id is not None:
        query += " AND course_id = ?"
        args.append(course_id)
    if unresolved_only:
        query += " AND resolved = 0"
    query += " ORDER BY created_at DESC;"
    with get_conn() as conn:
        rows = conn.execute(query, tuple(args)).fetchall()
    for row in rows:
        row["resolved"] = bool(row["resolved"])
    return rows


def set_setting(key: str, value: str) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO settings(key, value)
            VALUES(?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value;
            """,
            (key, value),
        )


def get_setting(key: str, default: str = "") -> str:
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?;", (key,)).fetchone()
    if row:
        return str(row["value"])
    return default


def delete_material(material_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM materials WHERE id = ?;", (material_id,)).fetchone()
        if not row:
            return None
        conn.execute("DELETE FROM materials WHERE id = ?;", (material_id,))
    row["topics"] = _from_json(row.pop("topics_json", "[]"), [])
    return row


def resolve_mistake(mistake_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE mistakes SET resolved = 1 WHERE id = ?;",
            (mistake_id,),
        )
    return cur.rowcount > 0


def delete_mistake(mistake_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM mistakes WHERE id = ?;", (mistake_id,))
    return cur.rowcount > 0
