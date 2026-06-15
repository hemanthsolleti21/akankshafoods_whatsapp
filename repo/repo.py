import sqlite3
import os

DB_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "logs.db")


def get_conn():
    os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS message_logs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp    TEXT NOT NULL,
            sender       TEXT,
            recipient    TEXT,
            template     TEXT,
            status       TEXT,
            sent_at      TEXT,
            delivered_at TEXT,
            request_id   TEXT,
            price        REAL DEFAULT 0
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_request_id ON message_logs(request_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp  ON message_logs(timestamp)")
    try:
        conn.execute("ALTER TABLE message_logs ADD COLUMN price REAL DEFAULT 0")
    except Exception:
        pass
    conn.commit()


def insert_message_log(conn, timestamp, sender, recipient, template, status, sent_at, request_id, price=0):
    conn.execute(
        "INSERT INTO message_logs (timestamp, sender, recipient, template, status, sent_at, request_id, price) VALUES (?,?,?,?,?,?,?,?)",
        (timestamp, sender, recipient, template, status, sent_at, request_id, price or 0)
    )
    conn.commit()


def build_where_clause(conditions: list[str]) -> str:
    return ("WHERE " + " AND ".join(conditions)) if conditions else ""

def find_by_request_id(conn, request_id, recipient: str = ""):
    if recipient:
        recipient_clean = recipient.lstrip("+")
        row = conn.execute(
            "SELECT id FROM message_logs WHERE request_id=? AND REPLACE(recipient,'+','')=? ORDER BY id DESC LIMIT 1",
            (request_id, recipient_clean)
        ).fetchone()
        if row:
            return row
        if len(recipient_clean) >= 10:
            last_10 = recipient_clean[-10:]
            row = conn.execute(
                "SELECT id FROM message_logs WHERE request_id=? AND REPLACE(recipient,'+','') LIKE ? ORDER BY id DESC LIMIT 1",
                (request_id, f"%{last_10}")
            ).fetchone()
            if row:
                return row
        return None
    return conn.execute(
        "SELECT id FROM message_logs WHERE request_id=? ORDER BY id DESC LIMIT 1",
        (request_id,)
    ).fetchone()


def find_by_recipient_pending(conn, recipient_clean):
    row = conn.execute(
        "SELECT id FROM message_logs WHERE REPLACE(recipient,'+','')=? AND status IN ('Submitted','Sent','Unknown') ORDER BY id DESC LIMIT 1",
        (recipient_clean,)
    ).fetchone()
    if row:
        return row
    if len(recipient_clean) >= 10:
        last_10 = recipient_clean[-10:]
        return conn.execute(
            "SELECT id FROM message_logs WHERE REPLACE(recipient,'+','') LIKE ? AND status IN ('Submitted','Sent','Unknown') ORDER BY id DESC LIMIT 1",
            (f"%{last_10}",)
        ).fetchone()
    return None


def update_status_by_id(conn, row_id, new_status, delivered_at, price=None):
    if price is not None and price > 0:
        conn.execute(
            "UPDATE message_logs SET status=?, delivered_at=COALESCE(NULLIF(?,''), delivered_at), price=? WHERE id=?",
            (new_status, delivered_at, price, row_id)
        )
    else:
        conn.execute(
            "UPDATE message_logs SET status=?, delivered_at=COALESCE(NULLIF(?,''), delivered_at) WHERE id=?",
            (new_status, delivered_at, row_id)
        )
    conn.commit()


def update_status_and_request_id_by_id(conn, row_id, new_status, delivered_at, request_id, price=None):
    if price is not None and price > 0:
        conn.execute(
            "UPDATE message_logs SET status=?, delivered_at=COALESCE(NULLIF(?,''), delivered_at), request_id=CASE WHEN request_id='' THEN ? ELSE request_id END, price=? WHERE id=?",
            (new_status, delivered_at, request_id, price, row_id)
        )
    else:
        conn.execute(
            "UPDATE message_logs SET status=?, delivered_at=COALESCE(NULLIF(?,''), delivered_at), request_id=CASE WHEN request_id='' THEN ? ELSE request_id END WHERE id=?",
            (new_status, delivered_at, request_id, row_id)
        )
    conn.commit()


def count_logs(conn, where_clause, params):
    return conn.execute(f"SELECT COUNT(*) FROM message_logs {where_clause}", params).fetchone()[0]


def fetch_logs_page(conn, where_clause, params, page_size, offset):
    return conn.execute(
        f"SELECT * FROM message_logs {where_clause} ORDER BY id DESC LIMIT ? OFFSET ?",
        params + [page_size, offset]
    ).fetchall()


def delete_old_logs(conn, cutoff_timestamp):
    conn.execute("DELETE FROM message_logs WHERE timestamp < ?", (cutoff_timestamp,))
    conn.commit()