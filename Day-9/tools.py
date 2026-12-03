"""
Day-9 Tools: Adapter pattern for save_order(order) (Google Sheets + CSV fallback),
Gmail SMTP_SSL invoice sender, email validation, and durable SQLite pending-request store.
"""

from email.message import EmailMessage
import json
from pathlib import Path
import re
import smtplib
import sqlite3
import time
from typing import Any, Callable, Dict, Optional
from uuid import uuid4

import gspread

try:
    from .config import BASE_DIR, Day9Config, load_day9_config
except ImportError:
    from config import BASE_DIR, Day9Config, load_day9_config

from day8.tools import (
    CSV_HEADERS,
    LOGGER,
    generate_invoice,
    save_order_csv,
    setup_logging,
)

# Ensure Day-9 logs also flow to Day-9/team.log + terminal
setup_logging(BASE_DIR / "team.log")

_EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_email(email: str) -> bool:
    """Validate email address format before sending customer invoice copies."""
    return bool(_EMAIL_REGEX.match(str(email or "").strip()))


# ---------------------------------------------------------------------------
# Google Sheets + CSV Fallback Adapter (keeps save_order(order) interface)
# ---------------------------------------------------------------------------


def save_order_google_sheets(
    order: Dict[str, Any],
    cfg: Day9Config,
    client_factory: Optional[Callable[[Path], Any]] = None,
) -> Dict[str, Any]:
    """
    Append an approved order row to Google Sheets using a Service Account.
    Raises descriptive errors on missing credentials, missing SHEET_ID, or API failures.
    """
    if not cfg.sheet_id:
        raise ValueError("SHEET_ID is not configured.")
    if not cfg.credentials_file.exists():
        raise FileNotFoundError(f"Service account file not found: {cfg.credentials_file.name}")

    factory = client_factory or (lambda path: gspread.service_account(filename=str(path)))
    gc = factory(cfg.credentials_file)
    spreadsheet = gc.open_by_key(cfg.sheet_id)
    worksheet = spreadsheet.sheet1

    existing_values = worksheet.get_all_values()
    if not existing_values:
        worksheet.append_row(CSV_HEADERS, value_input_option="USER_ENTERED")

    row = [order.get(col, "") for col in CSV_HEADERS]
    worksheet.append_row(row, value_input_option="USER_ENTERED")

    LOGGER.info("Order %s appended to Google Sheets (sheet=%s).", order.get("order_id"), cfg.sheet_id[:6] + "...")
    return {
        "saved": True,
        "storage": "google_sheets",
        "order_id": order.get("order_id"),
        "order": order,
    }


def save_order(
    order: Dict[str, Any],
    cfg: Day9Config | None = None,
    sheets_client_factory: Optional[Callable[[Path], Any]] = None,
) -> Dict[str, Any]:
    """
    Adapter Pattern: keeps save_order(order) identical for OperationsAgent.
    Tries Google Sheets when configured; falls back to CSV on any failure so
    approved orders are never lost.
    """
    config = cfg or load_day9_config()
    order_id = str(order.get("order_id") or f"SC-{uuid4().hex[:6].upper()}")
    enriched = {
        **order,
        "order_id": order_id,
        "status": "CONFIRMED",
    }

    if config.sheet_id and (config.credentials_file.exists() or sheets_client_factory is not None):
        try:
            return save_order_google_sheets(
                enriched,
                cfg=config,
                client_factory=sheets_client_factory,
            )
        except Exception as exc:
            LOGGER.error(
                "Google Sheets save failed (%s: %s); falling back to CSV storage.",
                type(exc).__name__,
                exc,
            )
            csv_res = save_order_csv(enriched, csv_path=config.orders_csv)
            csv_res["storage"] = "csv_fallback"
            csv_res["fallback_reason"] = f"{type(exc).__name__}: {exc}"
            return csv_res

    LOGGER.info("Google Sheets not configured; saving order %s to CSV storage.", order_id)
    return save_order_csv(enriched, csv_path=config.orders_csv)


# ---------------------------------------------------------------------------
# Gmail SMTP_SSL Notification (Port 465)
# ---------------------------------------------------------------------------


def send_invoice_email(
    order: Dict[str, Any],
    invoice_text: str,
    cfg: Day9Config | None = None,
    smtp_factory: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    """
    Send confirmed invoice copy to OWNER_EMAIL (and validated customer email if present)
    using Gmail SMTP_SSL on port 465 with an App Password.
    Never claims email was sent if sending failed.
    """
    config = cfg or load_day9_config()
    if not (config.gmail_address and config.gmail_app_password and config.owner_email):
        LOGGER.warning("Gmail SMTP not configured; invoice email skipped.")
        return {"sent": False, "reason": "Gmail SMTP credentials not configured."}

    recipients = [config.owner_email]
    customer_contact = str(order.get("contact", "")).strip()
    if validate_email(customer_contact) and customer_contact.lower() != config.owner_email.lower():
        recipients.append(customer_contact)

    msg = EmailMessage()
    msg["Subject"] = f"Sweet Crumbs Confirmed Invoice - {order.get('order_id', 'ORDER')}"
    msg["From"] = config.gmail_address
    msg["To"] = ", ".join(recipients)
    msg.set_content(
        "Hello,\n\n"
        "A new Sweet Crumbs order has been approved and confirmed.\n\n"
        f"{invoice_text}\n\n"
        "Regards,\nSweet Crumbs Operations Agent"
    )

    connector = smtp_factory or (lambda host, port: smtplib.SMTP_SSL(host, port, timeout=10))
    try:
        with connector("smtp.gmail.com", 465) as server:
            server.login(config.gmail_address, config.gmail_app_password)
            server.send_message(msg)
        LOGGER.info("Invoice email sent via Gmail SMTP_SSL for order %s.", order.get("order_id"))
        return {"sent": True, "recipients": recipients}
    except Exception as exc:
        LOGGER.error("Gmail SMTP send failed (%s); order remains saved.", type(exc).__name__)
        return {"sent": False, "error": f"{type(exc).__name__}: {exc}"}


# ---------------------------------------------------------------------------
# Durable Pending Approval Store (SQLite)
# ---------------------------------------------------------------------------


class PendingRequestStore:
    """
    Durable SQLite store mapping Telegram pending approval thread IDs to customer chat IDs.
    Prevents duplicate approvals, rejects expired requests, and survives bot restarts.
    """

    def __init__(self, db_path: Path | None = None, ttl_seconds: int = 1800) -> None:
        cfg = load_day9_config()
        self.db_path = db_path or cfg.pending_db
        self.ttl_seconds = ttl_seconds
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pending_requests (
                    thread_id TEXT PRIMARY KEY,
                    customer_chat_id TEXT NOT NULL,
                    order_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    def create_pending(self, thread_id: str, customer_chat_id: str, order: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO pending_requests
                (thread_id, customer_chat_id, order_json, status, created_at)
                VALUES (?, ?, ?, 'PENDING', ?)
                """,
                (thread_id, str(customer_chat_id), json.dumps(order), time.time()),
            )
            conn.commit()

    def get_pending(self, thread_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT thread_id, customer_chat_id, order_json, status, created_at FROM pending_requests WHERE thread_id = ?",
                (thread_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "thread_id": row[0],
            "customer_chat_id": row[1],
            "order": json.loads(row[2]),
            "status": row[3],
            "created_at": float(row[4]),
        }

    def claim_decision(self, thread_id: str, approved: bool) -> Dict[str, Any]:
        """
        Atomically transition a PENDING request to APPROVED or DECLINED.
        Returns {'ok': True/False, 'reason': ..., 'record': ...}.
        """
        record = self.get_pending(thread_id)
        if record is None:
            return {"ok": False, "reason": "missing", "record": None}

        if time.time() - record["created_at"] > self.ttl_seconds and record["status"] == "PENDING":
            with self._connect() as conn:
                conn.execute(
                    "UPDATE pending_requests SET status = 'EXPIRED' WHERE thread_id = ? AND status = 'PENDING'",
                    (thread_id,),
                )
                conn.commit()
            record["status"] = "EXPIRED"
            return {"ok": False, "reason": "expired", "record": record}

        new_status = "APPROVED" if approved else "DECLINED"
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE pending_requests SET status = ? WHERE thread_id = ? AND status = 'PENDING'",
                (new_status, thread_id),
            )
            conn.commit()
            updated = cur.rowcount

        if updated == 0:
            return {"ok": False, "reason": "already_processed", "record": record}

        record["status"] = new_status
        return {"ok": True, "reason": "claimed", "record": record}
