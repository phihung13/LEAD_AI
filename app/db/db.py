import sqlite3
from typing import Dict, Any

import os

DB_FILE = os.path.join(os.path.dirname(__file__), "../../data/leads.db")


def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def column_exists(cursor, table_name: str, column_name: str) -> bool:
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = cursor.fetchall()
    return any(col["name"] == column_name for col in columns)


def init_db():
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        company TEXT NOT NULL,
        need TEXT NOT NULL,
        label TEXT,
        reason TEXT,
        route TEXT,
        status TEXT,
        chat_history TEXT DEFAULT '[]',
        chat_summary TEXT DEFAULT '',
        next_action TEXT,
        followup_note TEXT,
        assigned_to TEXT,
        last_contact_at TEXT,
        ai_paused INTEGER DEFAULT 0,
        channel TEXT DEFAULT 'web',
        external_user_id TEXT,
        external_thread_id TEXT,
        memory_state TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Nếu bảng cũ đã tồn tại thì thêm cột thiếu
    extra_columns = {
        "status": "TEXT",
        "chat_history": "TEXT DEFAULT '[]'",
        "chat_summary": "TEXT DEFAULT ''",
        "next_action": "TEXT",
        "followup_note": "TEXT",
        "assigned_to": "TEXT",
        "last_contact_at": "TEXT",
        "ai_paused": "INTEGER DEFAULT 0",
        "sales_stage": "INTEGER DEFAULT 0",  # 0=Greet → 4=Close
        "channel": "TEXT DEFAULT 'web'",
        "external_user_id": "TEXT",
        "external_thread_id": "TEXT",
        "memory_state": "TEXT"
    }


    for col_name, col_type in extra_columns.items():
        if not column_exists(cursor, "leads", col_name):
            cursor.execute(f"ALTER TABLE leads ADD COLUMN {col_name} {col_type}")

    conn.commit()
    conn.close()


def create_lead(data: Dict[str, Any]):
    init_db()
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO leads (
        name, email, company, need,
        label, reason, route, status,
        chat_history, chat_summary,
        channel, external_user_id, external_thread_id
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("name", "Unknown"),
        data.get("email", "unknown@email.com"),
        data.get("company", "unknown"),
        data.get("need", ""),
        data.get("label"),
        data.get("reason"),
        data.get("route"),
        data.get("status"),
        data.get("chat_history", "[]"),
        data.get("chat_summary", ""),
        data.get("channel", "web"),
        data.get("external_user_id"),
        data.get("external_thread_id"),
    ))

    lead_id = cursor.lastrowid
    conn.commit()

    cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def list_leads():
    init_db()
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM leads ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_lead(lead_id: int):
    init_db()
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_lead_by_external_identity(channel: str, external_user_id: str, external_thread_id: str | None = None):
    init_db()
    conn = get_conn()
    cursor = conn.cursor()

    if external_thread_id:
        cursor.execute("""
            SELECT * FROM leads
            WHERE channel = ? AND external_user_id = ? AND external_thread_id = ?
            ORDER BY id DESC LIMIT 1
        """, (channel, external_user_id, external_thread_id))
    else:
        cursor.execute("""
            SELECT * FROM leads
            WHERE channel = ? AND external_user_id = ?
            ORDER BY id DESC LIMIT 1
        """, (channel, external_user_id))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_lead(lead_id: int, data: Dict[str, Any]):
    init_db()
    conn = get_conn()
    cursor = conn.cursor()

    old_lead = get_lead(lead_id)
    if not old_lead:
        conn.close()
        return None

    allowed_fields = [
        "name", "email", "company", "need",
        "label", "reason", "route", "status",
        "chat_history", "chat_summary",
        "next_action", "followup_note", "assigned_to", "last_contact_at",
        "ai_paused",
        "channel", "external_user_id", "external_thread_id",
        "memory_state"
    ]

    merged = old_lead.copy()
    for field in allowed_fields:
        if field in data:
            merged[field] = data[field]

    cursor.execute("""
    UPDATE leads
    SET
        name = ?,
        email = ?,
        company = ?,
        need = ?,
        label = ?,
        reason = ?,
        route = ?,
        status = ?,
        chat_history = ?,
        chat_summary = ?,
        next_action = ?,
        followup_note = ?,
        assigned_to = ?,
        last_contact_at = ?,
        ai_paused = ?,
        channel = ?,
        external_user_id = ?,
        external_thread_id = ?,
        memory_state = ?
    WHERE id = ?
    """, (
        merged.get("name"),
        merged.get("email"),
        merged.get("company"),
        merged.get("need"),
        merged.get("label"),
        merged.get("reason"),
        merged.get("route"),
        merged.get("status"),
        merged.get("chat_history", "[]"),
        merged.get("chat_summary", ""),
        merged.get("next_action"),
        merged.get("followup_note"),
        merged.get("assigned_to"),
        merged.get("last_contact_at"),
        merged.get("ai_paused", 0),
        merged.get("channel", "web"),
        merged.get("external_user_id"),
        merged.get("external_thread_id"),
        merged.get("memory_state"),
        lead_id
    ))

    conn.commit()
    cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def update_lead_analysis(lead_id: int, label, reason, route, status):
    return update_lead(lead_id, {
        "label": label,
        "reason": reason,
        "route": route,
        "status": status
    })


def delete_lead(lead_id: int):
    init_db()
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM leads WHERE id = ?", (lead_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted