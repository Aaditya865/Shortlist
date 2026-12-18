"""SQLite storage. Connections are short-lived and shared by no other request."""
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from flask import g, has_request_context

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
DATABASE = ROOT / (os.getenv("DATABASE_PATH") or "tracker.db")
STATUSES = ("Applied", "OA", "Interview", "Offer", "Rejected")
SOURCES = ("LinkedIn", "Internshala", "Campus", "Referral", "Other")


def database_path():
    if has_request_context() and "database" in g:
        return g.database
    return DATABASE


@contextmanager
def connection():
    conn = sqlite3.connect(database_path())
    conn.row_factory = sqlite3.Row
    try:
        with conn:  # Commit on success, roll back on error.
            yield conn
    finally:
        conn.close()


def init_db():
    database_path().parent.mkdir(parents=True, exist_ok=True)
    with connection() as conn:
        conn.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))


def validate(data):
    """Normalize HTML form values before saving. Blank dates become SQL NULL."""
    fields = ("company", "role", "source", "applied_on", "deadline", "status", "notes")
    values = {key: (data.get(key) or "").strip() for key in fields}
    if not values["company"]:
        raise ValueError("Enter a company name.")
    values["status"] = values["status"] or "Applied"
    if values["status"] not in STATUSES:
        raise ValueError("Choose a valid status.")
    values["source"] = values["source"] or None
    if values["source"] and values["source"] not in SOURCES:
        raise ValueError("Choose a valid source.")
    for key in ("applied_on", "deadline"):
        value = values[key]
        try:
            values[key] = date.fromisoformat(value).isoformat() if value else None
        except ValueError:
            raise ValueError("Use a valid date in YYYY-MM-DD format.") from None
    if values["deadline"] and values["applied_on"] and values["deadline"] < values["applied_on"]:
        raise ValueError("Deadline cannot be before the application date.")
    return values


INSERT = """
    INSERT INTO applications (company, role, source, applied_on, deadline, status, notes)
    VALUES (:company, :role, :source, :applied_on, :deadline, :status, :notes)
"""


def add_application(data):
    with connection() as conn:
        return conn.execute(INSERT, validate(data)).lastrowid


def seed_if_empty(rows):
    with connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT 1 FROM applications LIMIT 1").fetchone():
            return False
        conn.executemany(INSERT, [validate(row) for row in rows])
        return True


def get_application(app_id):
    with connection() as conn:
        return conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()


def list_applications(search="", status="", today=None):
    # ISO dates sort chronologically. Put upcoming deadlines first,
    # then overdue ones (most recent first), then undated applications.
    sql = """
        SELECT *, CAST(julianday(deadline) - julianday(:today) AS INTEGER) AS days_left
        FROM applications
        WHERE (:status = '' OR status = :status)
          AND (instr(lower(company), lower(:search)) > 0
               OR instr(lower(coalesce(role, '')), lower(:search)) > 0)
        ORDER BY CASE WHEN deadline >= :today THEN 0
                      WHEN deadline < :today THEN 1 ELSE 2 END,
                 CASE WHEN deadline >= :today THEN deadline END ASC,
                 deadline DESC, id DESC
    """
    params = {"search": search.strip(), "status": status, "today": today or date.today().isoformat()}
    with connection() as conn:
        return conn.execute(sql, params).fetchall()


def update_application(app_id, data):
    values = validate(data)
    values["id"] = app_id
    with connection() as conn:
        result = conn.execute("""
            UPDATE applications SET company=:company, role=:role, source=:source,
                applied_on=:applied_on, deadline=:deadline, status=:status, notes=:notes
            WHERE id=:id
        """, values)
        return result.rowcount == 1


def update_status(app_id, status):
    if status not in STATUSES:
        raise ValueError("Choose a valid status.")
    with connection() as conn:
        result = conn.execute("UPDATE applications SET status=? WHERE id=?", (status, app_id))
        return result.rowcount == 1


def delete_application(app_id):
    with connection() as conn:
        return conn.execute("DELETE FROM applications WHERE id=?", (app_id,)).rowcount == 1


def get_stats():
    # Execute the documented queries directly so the reference stays current.
    queries = {}
    for section in (ROOT / "queries.sql").read_text(encoding="utf-8").split("-- name: ")[1:]:
        name, sql = section.split("\n", 1)
        queries[name.strip()] = sql
    with connection() as conn:
        return {
            "summary": conn.execute(queries["summary"]).fetchone(),
            "stages": conn.execute(queries["by_status"]).fetchall(),
            "sources": conn.execute(queries["by_source"]).fetchall(),
        }
