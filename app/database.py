import sqlite3
import json
import uuid
import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from app.config import settings

def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize SQLite tables."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        created_at TEXT NOT NULL,
        sketch_filename TEXT,
        framework TEXT DEFAULT 'html_css',
        vlm_model TEXT,
        codegen_model TEXT,
        structured_json TEXT,
        generated_code TEXT,
        history TEXT DEFAULT '[]'
    )
    """)
    conn.commit()
    conn.close()

def create_session(
    sketch_filename: str,
    framework: str,
    vlm_model: str,
    codegen_model: str,
    structured_json: str,
    generated_code: str
) -> str:
    """Create a new session record and return session UUID."""
    session_id = str(uuid.uuid4())
    created_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO sessions (id, created_at, sketch_filename, framework, vlm_model, codegen_model, structured_json, generated_code, history)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        session_id,
        created_at,
        sketch_filename,
        framework,
        vlm_model,
        codegen_model,
        structured_json,
        generated_code,
        json.dumps([])
    ))
    conn.commit()
    conn.close()
    return session_id

def get_session(session_id: str) -> Optional[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        data = dict(row)
        data['history'] = json.loads(data['history']) if data.get('history') else []
        return data
    return None

def update_session_refinement(session_id: str, new_code: str, user_instruction: str) -> bool:
    session = get_session(session_id)
    if not session:
        return False

    history = session.get('history', [])
    history.append({
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "instruction": user_instruction,
        "code_snapshot": new_code
    })

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE sessions
        SET generated_code = ?, history = ?
        WHERE id = ?
    """, (new_code, json.dumps(history), session_id))
    conn.commit()
    conn.close()
    return True

def list_recent_sessions(limit: int = 30) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, created_at, sketch_filename, framework, vlm_model FROM sessions ORDER BY created_at DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_session(session_id: str) -> bool:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

# Initialize DB on module import
init_db()
