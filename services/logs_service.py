from datetime import datetime, timedelta
from repo import repo
import threading


db_lock = threading.Lock()


def init_db():
    with repo.get_conn() as conn:
        repo.create_tables(conn)


def add_message_log(sender: str, recipient: str, template: str, status: str, sent_at: str = "", request_id: str = "", price: float = 0):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_lock:
        with repo.get_conn() as conn:
            repo.insert_message_log(conn, timestamp=now, sender=sender, recipient=recipient, template=template or "–", 
                                    status=status.capitalize(), sent_at=sent_at or now, request_id=request_id or "",
                                    price=price or 0)


def update_message_status(request_id: str, new_status: str, delivered_at: str = "", recipient: str = "", price: float = None) -> bool:
    updated = False
    with db_lock:
        with repo.get_conn() as conn:
            if request_id:
                row = repo.find_by_request_id(conn, request_id, recipient=recipient)
                if row:
                    repo.update_status_by_id(conn, row["id"], new_status.capitalize(), delivered_at, price=price)
                    updated = True

            if not updated and recipient:
                row = repo.find_by_recipient_pending(conn, recipient.lstrip("+"))
                if row:
                    repo.update_status_and_request_id_by_id(conn, row["id"], new_status.capitalize(), delivered_at, request_id, price=price)
                    updated = True
    return updated


def get_message_logs(page: int = 1, page_size: int = 100, status: str = None, template: str = None) -> dict:
    offset = (page - 1) * page_size
    conditions, params = [], []

    if status:
        conditions.append("LOWER(status)=?")
        params.append(status.lower())
    if template:    
        conditions.append("LOWER(template) LIKE ?")
        params.append(f"%{template.lower()}%")

    where = repo.build_where_clause(conditions)
    with repo.get_conn() as conn:
        total = repo.count_logs(conn, where, params)
        rows = repo.fetch_logs_page(conn, where, params, page_size, offset)
    return {"total": total, "page": page, "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size),
            "data": [dict(r) for r in rows]}


def cleanup_old_logs(days: int = 2):
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    with db_lock:
        with repo.get_conn() as conn:
            repo.delete_old_logs(conn, cutoff)


init_db()